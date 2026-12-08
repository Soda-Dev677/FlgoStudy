"""Regression checks for relocated entry points, paths and suite subprocesses."""

import contextlib
import importlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from experiments.config import ROOT, load_config
from experiments.runner import COMMANDS, main
from experiments import suite


class ExperimentStructureTests(unittest.TestCase):
    def test_config_paths_still_resolve_from_repository_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.chdir(directory):
                path, config = load_config("configs/fedavg_mnist.json")
        self.assertEqual(path, ROOT / "configs/fedavg_mnist.json")
        self.assertEqual(config["task_path"], "tasks/mnist_iid_10clients")

    def test_dispatch_preserves_command_options(self):
        for command, name in COMMANDS.items():
            with self.subTest(command=command):
                module = importlib.import_module(name)
                with patch.object(module, "main") as entry:
                    main([command, "--help"])
                entry.assert_called_once_with(["--help"])

    def test_every_console_command_has_help_without_training(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = subprocess.run(
                    [sys.executable, "-m", "experiments", command, "--help"],
                    cwd=ROOT, capture_output=True, text=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("usage:", result.stdout)

    def test_suite_launches_relocated_comparison_with_fresh_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "suite"
            with patch.object(suite, "SUITE", output), patch.object(
                suite.subprocess, "run", return_value=SimpleNamespace(returncode=0)
            ) as run, contextlib.redirect_stdout(io.StringIO()):
                suite.main(["--smoke"])
            self.assertEqual(run.call_count, 3)
            for call in run.call_args_list:
                argv = call.args[0]
                self.assertEqual(argv[:5], [sys.executable, "-u", "-m", "experiments", "compare"])
                self.assertEqual(call.kwargs["cwd"], ROOT)
                self.assertTrue(Path(argv[argv.index("--config") + 1]).is_file())
            status = json.loads((output / "smoke/status.json").read_text())
            self.assertEqual(len(status["completed"]), 3)

    def test_suite_refuses_legacy_source_manifest_without_overwriting_results(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "suite"
            with patch.object(suite, "SUITE", output), patch.object(
                suite.subprocess, "run", return_value=SimpleNamespace(returncode=0)
            ), contextlib.redirect_stdout(io.StringIO()):
                suite.main(["--smoke"])
            config = json.loads((output / "smoke/configs/combined_seed_0_fedavg.json").read_text())
            summary = output / "smoke/combined/seed_0/fedavg/summary.json"
            summary.parent.mkdir(parents=True)
            original = json.dumps({"protocol": config, "source_manifest": {"run_comparison.py": "old-hash"}})
            summary.write_text(original)
            before = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
            with patch.object(suite, "SUITE", output), patch.object(suite.subprocess, "run") as run:
                with self.assertRaisesRegex(RuntimeError, "use --output-dir"):
                    suite.main(["--smoke"])
                run.assert_not_called()
            self.assertEqual(summary.read_text(), original)
            after = {p.relative_to(output): p.read_bytes() for p in output.rglob("*") if p.is_file()}
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
