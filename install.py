#!/usr/bin/env python3
"""Install the pinned Qwen4 Mac assets in the current user's home."""

import argparse
from contextlib import suppress
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile


SOURCE = Path(__file__).resolve().parent
MIN_FREE = 3_000_000_000
DSH_FILES = {
    "cordis.patch.yml": "cordis.patch.yml",
    "package.json": "app/package.json",
    "package-lock.json": "app/package-lock.json",
}
DSH_CLI = "app/node_modules/@deepseek-ai/dsh/lib/bin.js"


def verify_file(path, asset):
    if not path.is_file() or path.stat().st_size != asset["size"]:
        raise ValueError(f"{path} 缺失或大小与发布记录不符。")
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != asset["sha256"]:
        raise ValueError(f"{path} 的 SHA-256 校验失败。")


def download_to_partial(asset, partial):
    if partial.is_symlink() or (partial.exists() and not partial.is_file()):
        raise ValueError(f"下载文件路径不可用。{partial}")
    if partial.exists() and partial.stat().st_size >= asset["size"]:
        return
    if shutil.disk_usage(partial.parent).free < MIN_FREE:
        raise RuntimeError("下载卷的实际空闲空间低于 3 GB。腾出空间后可以继续下载。")
    command = [
        "/usr/bin/curl", "--fail", "--location", "--no-progress-meter", "--show-error",
        "--connect-timeout", "15", "--retry", "3", "--retry-delay", "2",
        "--proto", "=https", "--proto-redir", "=https", "--max-filesize", str(asset["size"]),
        "--continue-at", "-", "--output", str(partial), asset["url"],
    ]
    print(f"正在下载 {asset['file']}", flush=True)
    process = subprocess.Popen(command)
    try:
        next_status = time.monotonic() + 20
        while process.poll() is None:
            free = shutil.disk_usage(partial.parent).free
            if free < MIN_FREE:
                raise RuntimeError("下载已暂停以保留系统空间。腾出空间后，再运行安装器即可续传。")
            if time.monotonic() >= next_status and partial.exists():
                print(f"  已下载 {partial.stat().st_size / 1e9:.2f} / {asset['size'] / 1e9:.2f} GB", flush=True)
                next_status = time.monotonic() + 30
            time.sleep(0.5)
        if process.returncode:
            raise RuntimeError(f"下载失败（curl {process.returncode}）。再次运行安装器可继续。")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def fetch(asset, destination):
    if destination.exists() or destination.is_symlink():
        verify_file(destination, asset)
        print(f"已验证 {destination.name}", flush=True)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    for attempt in range(2):
        download_to_partial(asset, partial)
        try:
            verify_file(partial, asset)
        except ValueError:
            if attempt:
                raise
            partial.unlink()
            print(f"{asset['file']} 校验失败，重新下载。", flush=True)
        else:
            os.link(partial, destination)
            partial.unlink()
            print(f"已验证 {destination.name}", flush=True)
            return


def check_runtime(runtime_dir, build):
    for name in ("llama-cli", "llama-server"):
        if not os.access(runtime_dir / name, os.X_OK):
            raise ValueError(f"运行器缺失或不可执行。{runtime_dir / name}")
    result = subprocess.run(
        [runtime_dir / "llama-server", "--version"], check=True, capture_output=True,
        text=True, timeout=15,
    )
    if f"build {build}," not in result.stdout + result.stderr:
        raise ValueError(f"{runtime_dir} 中的 llama.cpp 构建版本与发布记录不符。")


def install_runtime(runtime, destination, state_dir):
    if not destination.exists():
        archive = state_dir / "downloads" / runtime["file"]
        fetch(runtime, archive)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="qwen-runtime-", dir=destination.parent) as staging:
            subprocess.run(["/usr/bin/tar", "-xzf", archive, "-C", staging], check=True)
            unpacked = Path(staging) / runtime["directory"]
            check_runtime(unpacked, runtime["build"])
            unpacked.rename(destination)
        archive.unlink()
    check_runtime(destination, runtime["build"])
    print(f"已验证 llama.cpp b{runtime['build']}", flush=True)


def check_image_runtime(destination):
    cli = destination / "sd-cli"
    if not os.access(cli, os.X_OK):
        raise ValueError(f"图像运行器缺失或不可执行。{cli}")
    result = subprocess.run([cli, "--help"], check=True, capture_output=True, text=True, timeout=15)
    if "--diffusion-model" not in result.stdout + result.stderr:
        raise ValueError(f"图像运行器与发布记录不符。{cli}")
    print(f"已验证图像运行器 {destination.name}", flush=True)


def install_image_runtime(runtime, destination, state_dir):
    if destination.exists():
        check_image_runtime(destination)
        return
    archive = state_dir / "downloads" / runtime["file"]
    fetch(runtime, archive)
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            member = Path(name)
            if member.is_absolute() or ".." in member.parts:
                raise ValueError(f"图像运行器压缩包含有无效路径。{name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qwen-image-runtime-", dir=destination.parent) as staging:
        candidate = Path(staging) / "runtime"
        candidate.mkdir()
        subprocess.run(["/usr/bin/unzip", "-q", archive, "-d", candidate], check=True)
        check_image_runtime(candidate)
        candidate.rename(destination)
    archive.unlink()


def check_dsh(dsh, destination):
    if destination.is_symlink():
        raise ValueError(f"DSH 安装目录不能是符号链接。{destination}")
    for source, relative_path in DSH_FILES.items():
        installed = destination / relative_path
        if not installed.is_file() or installed.read_bytes() != (SOURCE / "dsh" / source).read_bytes():
            raise ValueError(f"DSH 文件与发布记录不符。{installed}")
    node = destination / "node/bin/node"
    result = subprocess.run([node, "--version"], check=True, capture_output=True, text=True, timeout=15)
    if result.stdout.strip() != dsh["node"]["version"]:
        raise ValueError(f"Node.js 版本与发布记录不符。{node}")
    cli = destination / DSH_CLI
    result = subprocess.run([node, cli, "--version"], check=True, capture_output=True, text=True, timeout=15)
    if result.stdout.strip() != dsh["version"]:
        raise ValueError(f"DSH 版本与发布记录不符。{cli}")
    print(f"已验证 DSH {dsh['version']} 和 Node.js {dsh['node']['version']}", flush=True)


def install_dsh(dsh, destination, state_dir):
    if destination.exists() or destination.is_symlink():
        check_dsh(dsh, destination)
        return
    runtime = dsh["node"]
    archive = state_dir / "downloads" / runtime["file"]
    fetch(runtime, archive)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qwen-dsh-", dir=destination.parent) as staging:
        staging = Path(staging)
        candidate = staging / "dsh"
        app = candidate / "app"
        app.mkdir(parents=True)
        subprocess.run(["/usr/bin/tar", "-xf", archive, "-C", staging], check=True)
        (staging / runtime["directory"]).rename(candidate / "node")
        for source, relative_path in DSH_FILES.items():
            shutil.copyfile(SOURCE / "dsh" / source, candidate / relative_path)

        npm = candidate / "node/lib/node_modules/npm/bin/npm-cli.js"
        npm_config = staging / "npm-global.conf"
        npm_config.touch()
        print(f"正在安装 DSH {dsh['version']} 及其锁定的依赖", flush=True)
        subprocess.run(
            [candidate / "node/bin/node", npm, "ci", "--cache", staging / "npm-cache",
             "--userconfig", os.devnull, "--globalconfig", npm_config,
             "--registry", "https://registry.npmjs.org/", "--ignore-scripts", "--no-audit", "--no-fund"],
            cwd=app, check=True,
        )
        check_dsh(dsh, candidate)
        candidate.rename(destination)
    archive.unlink()


def check_entry(source, destination, *, required):
    if not (required or destination.exists() or destination.is_symlink()):
        return
    if (destination.is_symlink() or not destination.is_file()
            or destination.read_bytes() != source.read_bytes() or not os.access(destination, os.X_OK)):
        raise ValueError(f"入口文件与发布版本不符。{destination}")


def install_entry(source, destination):
    if destination.exists():
        check_entry(source, destination, required=True)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qwen-entry-", dir=destination.parent) as staging:
        temporary = Path(staging) / source.name
        shutil.copyfile(source, temporary)
        temporary.chmod(0o755)
        os.link(temporary, destination)


def model_assets(model):
    base_url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}"
    if "quantization" in model:
        base_url += f"/{model['quantization']}"
    for asset in model["files"]:
        yield {**asset, "url": f"{base_url}/{asset['file']}"}


def apply_install(home, manifest, *, check, with_dsh=False, with_atomic=False, with_image=False,
                  with_cyber=False):
    runtime = manifest["runtime"]
    model = manifest["model"]
    runtime_dir = home / ".local/opt" / runtime["directory"]
    model_dir = home / "Models" / model["directory"]
    state_dir = home / ".local/state/qwen4-35b"
    dsh_dir = home / ".local/opt/qwen-dsh"
    entries = [
        (SOURCE / "bin" / name, home / ".local/bin" / name) for name in ("qwen", "qwen-work", "qwen-model")
    ]
    entries.append((SOURCE / "bin/start.command", model_dir / "start.command"))
    downloads = [(model_dir, model_assets(model))]
    if with_atomic:
        atomic = manifest["atomic"]
        atomic_dir = home / "Models" / atomic["directory"]
        downloads.append((atomic_dir, model_assets(atomic)))
        entries.extend([
            (SOURCE / "bin/start-atomic.command", atomic_dir / "start-full.command"),
            (SOURCE / "bin/start-atomic-lora.command", atomic_dir / "start-lora.command"),
        ])
    if with_cyber:
        cyber = manifest["cyber"]
        cyber_dir = home / "Models" / cyber["directory"]
        downloads.append((cyber_dir, model_assets(cyber)))
        entries.append((SOURCE / "bin/start-cyber-lora.command", cyber_dir / "start-lora.command"))
    if with_image:
        image = manifest["image"]
        image_dir = home / "Models" / image["directory"]
        image_runtime = home / ".local/opt" / image["runtime"]["directory"]
        downloads.append((image_dir, image["files"]))
        entries.append((SOURCE / "bin/generate-image.command", image_dir / "generate.command"))
    if with_dsh:
        entries.append((SOURCE / "bin/qwen-dsh", home / ".local/bin/qwen-dsh"))
    for source, destination in entries:
        check_entry(source, destination, required=check)

    if check:
        check_runtime(runtime_dir, runtime["build"])
        if with_image:
            check_image_runtime(image_runtime)
        for directory, assets in downloads:
            for asset in assets:
                verify_file(directory / asset["file"], asset)
                print(f"已验证 {asset['file']}", flush=True)
        if with_dsh:
            check_dsh(manifest["dsh"], dsh_dir)
        print("运行器、模型权重和终端入口均已通过检查。")
        return

    state_dir.mkdir(parents=True, exist_ok=True)
    with (state_dir / "install.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("已有一个 Qwen 安装正在进行。") from error
        install_runtime(runtime, runtime_dir, state_dir)
        if with_image:
            install_image_runtime(image["runtime"], image_runtime, state_dir)
        for directory, assets in downloads:
            for asset in assets:
                fetch(asset, directory / asset["file"])
        if with_dsh:
            install_dsh(manifest["dsh"], dsh_dir, state_dir)
        for source, destination in entries:
            install_entry(source, destination)
    print("安装完成。输入 qwen-model 选择模型，或者运行 qwen、qwen-work。")
    if with_dsh:
        print('DSH 已安装。在项目目录运行 qwen-dsh "你的任务"。')
    if not shutil.which("qwen"):
        print('将 ~/.local/bin 加入 PATH 后可直接使用命令。\nexport PATH="$HOME/.local/bin:$PATH"')


def main():
    parser = argparse.ArgumentParser(description="在 Apple Silicon Mac 上安装 Qwen4 Mac。")
    parser.add_argument("--check", action="store_true", help="只校验当前安装")
    parser.add_argument("--with-dsh", action="store_true", help="安装或校验可选的 DeepSeek Harness 终端入口")
    parser.add_argument("--with-atomic", action="store_true", help="安装或校验完整 AtomicChat GGUF 和 LoRA")
    parser.add_argument("--with-cyber", action="store_true", help="安装或校验 Qwen4-35B-A3B-Cyber LoRA")
    parser.add_argument("--with-image", action="store_true", help="安装或校验 Qwen Image 2.1 及其三个模型组件")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        parser.error("需要 Python 3.9 或更高版本。")
    if sys.platform != "darwin" or platform.machine() != "arm64":
        parser.error("请选择 Apple Silicon Mac 上原生 arm64 的 Python。")
    manifest = json.loads((SOURCE / "assets.json").read_text(encoding="utf-8"))
    try:
        apply_install(Path.home(), manifest, check=args.check, with_dsh=args.with_dsh,
                      with_atomic=args.with_atomic, with_image=args.with_image,
                      with_cyber=args.with_cyber)
    except KeyboardInterrupt:
        print("\n安装已暂停。再次运行可继续下载。", file=sys.stderr)
        raise SystemExit(130)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
