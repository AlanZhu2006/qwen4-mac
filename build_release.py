"""Create a release archive and checksum from the pinned Git tag."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parent


def main():
    version = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))["version"]
    expected_tag = f"v{version}"
    parser = argparse.ArgumentParser(description="从 Git 标签打包安装脚本和校验清单。")
    parser.add_argument("tag", nargs="?", default=expected_tag)
    args = parser.parse_args()
    if args.tag != expected_tag:
        parser.error(f"assets.json 对应的发布标签是 {expected_tag}。")

    ref = f"refs/tags/{args.tag}"
    tagged_manifest = json.loads(subprocess.check_output(["git", "show", f"{ref}:assets.json"], cwd=ROOT))
    if tagged_manifest["version"] != version:
        parser.error("标签中的版本与当前发布版本不符。")
    prefix = f"qwen4-mac-{args.tag}"
    tar_data = subprocess.check_output(
        ["git", "-c", "tar.umask=0002", "archive", "--format=tar", f"--prefix={prefix}/", ref],
        cwd=ROOT,
    )
    output = ROOT / "dist"
    output.mkdir(exist_ok=True)
    archive = output / f"{prefix}-macos-arm64.tar.gz"
    with archive.open("wb") as handle:
        with gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as compressed:
            compressed.write(tar_data)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_name(archive.name + ".sha256").write_text(
        f"{digest}  {archive.name}\n", encoding="ascii"
    )
    print(archive.relative_to(ROOT))


if __name__ == "__main__":
    main()
