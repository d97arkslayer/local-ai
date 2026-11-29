"""CLI tests that need no GPU and touch no running service (ports point at nothing)."""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "local-ai"


class CliTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        tmp = Path(cls.tmp.name)
        (tmp / "m.gguf").write_bytes(b"\0" * 1024)
        (tmp / "models.ini").write_text(textwrap.dedent(f"""\
            version = 1
            [*]
            ctx-size = 4096
            [tiny]
            model = {tmp}/m.gguf
            [other]
            model = {tmp}/missing.gguf
            """))
        (tmp / "comfy").mkdir()
        (tmp / "config.toml").write_text(textwrap.dedent(f"""\
            [llm]
            port = 18999
            unit = "local-ai-test-llm.service"
            models_ini = "{tmp}/models.ini"
            [comfy]
            port = 18998
            unit = "local-ai-test-comfy.service"
            models_dir = "{tmp}/comfy"
            [[pipelines]]
            name = "img"
            kind = "image"
            model = "Test"
            run = "true"
            files = ["x.safetensors"]
            """))
        cls.env = {**os.environ, "LOCAL_AI_CONFIG": str(tmp / "config.toml")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(CLI), *args], env=self.env, capture_output=True, text=True, timeout=60)

    def test_help_exits_zero(self):
        r = self.run_cli("help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("USAGE", r.stdout)

    def test_no_args_prints_help(self):
        self.assertIn("COMMANDS", self.run_cli().stdout)

    def test_unknown_command_exits_two(self):
        r = self.run_cli("frobnicate")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown command", r.stderr)

    def test_unknown_service_exits_two(self):
        r = self.run_cli("up", "nope")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown service", r.stderr)

    def test_firecrawl_hidden_when_disabled(self):
        self.assertEqual(self.run_cli("up", "firecrawl").returncode, 2)

    def test_models_reads_preset_when_router_down(self):
        r = self.run_cli("models", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        ids = {m["id"]: m for m in data["llm"]}
        self.assertEqual(set(ids), {"tiny", "other"})
        self.assertEqual(ids["tiny"]["status"], "router down")
        self.assertIsNone(ids["other"]["size_gb"])
        self.assertEqual(data["comfy_pipelines"][0]["installed"], False)

    def test_status_json_shape(self):
        r = self.run_cli("status", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(set(data["services"]), {"llm", "comfy"})
        self.assertFalse(data["services"]["llm"]["running"])

    def test_test_with_nothing_running_fails_cleanly(self):
        r = self.run_cli("test")
        self.assertEqual(r.returncode, 1)
        self.assertIn("nothing is running", r.stderr)


if __name__ == "__main__":
    unittest.main()
