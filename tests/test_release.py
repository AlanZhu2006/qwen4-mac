import hashlib
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
INSTALL = runpy.run_path(str(ROOT / "install.py"))
WORK = runpy.run_path(str(ROOT / "bin/qwen-work"))
MENU = runpy.run_path(str(ROOT / "bin/qwen-model"))


class InstallerTest(unittest.TestCase):
    def test_model_choices_match_the_download_manifest(self):
        manifest = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
        assets = {
            key: {item["file"]: item["size"] for item in manifest[key]["files"]}
            for key in ("model", "atomic", "cyber", "image")
        }
        menu = {
            mode: {path.name: size for path, size in files.items()}
            for mode, files in MENU["REQUIRED"].items()
        }
        self.assertEqual(menu["unsloth"], assets["model"])
        self.assertEqual(menu["atomic"], {name: size for name, size in assets["atomic"].items()
                                          if "-of-" in name})
        self.assertEqual(menu["atomic-lora"], {**assets["model"], **{
            name: size for name, size in assets["atomic"].items() if name.endswith("-LoRA.gguf")
        }})
        self.assertEqual(menu["cyber-lora"], {**assets["model"], **assets["cyber"]})
        self.assertEqual(menu["image"], assets["image"])

    def test_lora_modes_point_at_their_required_adapter(self):
        for mode, adapter in MENU["LORA_PATHS"].items():
            with self.subTest(mode=mode):
                self.assertIn(adapter, MENU["REQUIRED"][mode])
                self.assertIn(adapter.name, (ROOT / "bin" / f"start-{mode}.command").read_text(encoding="utf-8"))

    def test_dsh_version_and_registry_dependencies_are_locked(self):
        manifest = json.loads((ROOT / "assets.json").read_text(encoding="utf-8"))
        package = json.loads((ROOT / "dsh/package.json").read_text(encoding="utf-8"))
        lock = json.loads((ROOT / "dsh/package-lock.json").read_text(encoding="utf-8"))["packages"]
        version = manifest["dsh"]["version"]
        self.assertEqual(package["dependencies"], {"@deepseek-ai/dsh": version})
        self.assertEqual(lock[""]["dependencies"], package["dependencies"])
        self.assertEqual(lock["node_modules/@deepseek-ai/dsh"]["version"], version)
        for name, dependency in lock.items():
            if name:
                with self.subTest(package=name):
                    self.assertTrue(dependency["resolved"].startswith("https://registry.npmjs.org/"))
                    self.assertTrue(dependency["integrity"].startswith(("sha256-", "sha384-", "sha512-")))

    def test_verified_partial_is_published_and_reused(self):
        data = b"test release asset"
        asset = {"file": "fixture", "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "fixture"
            partial = Path(directory) / "fixture.part"
            partial.write_bytes(data)
            INSTALL["fetch"](asset, destination)
            INSTALL["fetch"](asset, destination)
            self.assertEqual(destination.read_bytes(), data)
            self.assertFalse(partial.exists())

    def test_different_launcher_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "qwen"
            target.write_text("existing command", encoding="utf-8")
            with self.assertRaises(ValueError):
                INSTALL["install_entry"](ROOT / "bin/qwen", target)
            self.assertEqual(target.read_text(encoding="utf-8"), "existing command")


class WorkTest(unittest.TestCase):
    def test_limits_scale_with_server_context(self):
        configure = WORK["configure_limits"]
        names = ("MAX_TOOL_RESULT", "MAX_TOOL_ROUNDS", "MAX_REPLY_TOKENS", "READ_LINES")
        original = {name: configure.__globals__[name] for name in names}
        try:
            configure(8192)
            self.assertEqual([configure.__globals__[name] for name in names], [1400, 6, 1536, 24])
            configure(32768)
            self.assertEqual([configure.__globals__[name] for name in names], [5600, 12, 4096, 96])
            configure(1048576)
            self.assertEqual(configure.__globals__["MAX_TOOL_RESULT"], 5600)
        finally:
            configure.__globals__.update(original)

    def test_project_edits_and_path_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            project = parent / "project"
            project.mkdir()
            outside = parent / "outside.txt"
            outside.write_text("outside\n", encoding="utf-8")
            (project / "link.txt").symlink_to(outside)
            fd = os.open(project, WORK["DIRECTORY_FLAGS"])
            try:
                WORK["create_file"](fd, "settings.txt", "mode=old\r\n")
                WORK["edit_file"](fd, "settings.txt", "mode=old", "mode=new")
                self.assertEqual((project / "settings.txt").read_bytes(), b"mode=new\r\n")
                with self.assertRaises(ValueError):
                    WORK["read_file"](fd, "../outside.txt")
                with self.assertRaises(OSError):
                    WORK["edit_file"](fd, "link.txt", "outside", "changed")
                self.assertEqual(outside.read_text(encoding="utf-8"), "outside\n")
            finally:
                os.close(fd)

    def test_repeated_tool_is_summarized_and_evidence_is_retained(self):
        answer = WORK["answer_prompt"]
        call = {
            "id": "first",
            "type": "function",
            "function": {"name": "run_command", "arguments": json.dumps({"command": "cat demo.cfg"})},
        }
        raw = "<tool_call>\n<function=run_command>\n</function>\n</tool_call>"
        tool_reply = lambda item: {"message": {"role": "assistant", "tool_calls": [item]}}
        text_reply = lambda text: {"message": {"role": "assistant", "content": text}}
        responses = iter([
            tool_reply(call),
            tool_reply({**call, "id": "repeat"}),
            text_reply(raw),
            text_reply("端口是 2222。"),
        ])
        requests = []
        executed = []

        def request(path, payload):
            if path.endswith("/input_tokens"):
                return {"input_tokens": 500}
            requests.append(payload)
            return {"choices": [next(responses)]}

        def execute(_fd, _workspace, item, *, full_access=False):
            executed.append(item["id"])
            return "DEMO_PORT=2222"

        history = []
        with patch.dict(answer.__globals__, request_json=request, run_tool=execute):
            result = answer(None, ROOT, "告诉我测试配置的端口。", history, 8192, full_access=True)

        self.assertEqual(executed, ["first"])
        self.assertTrue(all("tools" not in request for request in requests[2:]))
        self.assertIn("2222", result)
        self.assertNotIn("<tool_call>", result)
        self.assertIn("DEMO_PORT=2222", history[-1]["content"])


if __name__ == "__main__":
    unittest.main()
