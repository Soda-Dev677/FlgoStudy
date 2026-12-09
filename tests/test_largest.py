"""LargeST preflight and result-accounting tests; no FLGo training or real dataset."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.benchmarks.largest.inputs import validate_task
from experiments.benchmarks.largest import run_experiment as run
from experiments.benchmarks.largest.runtime import json_safe


class TaskValidationTests(unittest.TestCase):
    def write_task(self, directory, clients):
        names = [f"Client{i:03d}" for i in range(len(clients))]
        (directory / "info").write_text(json.dumps(
            {"benchmark": "unused", "num_clients": len(clients), "partitioner": "Deconcat"}))
        payload = {"client_names": names}
        payload.update({name: {"data": indices} for name, indices in zip(names, clients)})
        (directory / "data.json").write_text(json.dumps(payload))

    def test_wrong_client_count_stops_before_any_benchmark_import(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.write_task(directory, [[0, 1, 2]])
            data = {"shape": (100, 51, 1), "metadata": {"n_train": 3}}
            with self.assertRaisesRegex(ValueError, "config tinh ra 2 nhom"):
                validate_task(directory, data, 50, 100, require_manifest=False)

    def test_same_counts_but_swapped_groups_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.write_task(directory, [[3, 4, 5], [0, 1, 2]])
            data = {"shape": (100, 51, 1), "metadata": {"n_train": 3}}
            with self.assertRaisesRegex(ValueError, "incorrect group/sample indices"):
                validate_task(directory, data, 50, 100, require_manifest=False)

    def test_wrong_data_fingerprint_rejected_even_when_counts_match(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.write_task(directory, [[0, 1, 2]])
            (directory / "largest_manifest.json").write_text(json.dumps({"data_fingerprint": "old"}))
            data = {"shape": (100, 50, 1), "metadata": {"n_train": 3}, "fingerprint": "new"}
            with self.assertRaisesRegex(ValueError, "data_fingerprint"):
                validate_task(directory, data, 50, 100)


class AccountingTests(unittest.TestCase):
    def test_threshold_uses_real_round_and_strictly_below_40(self):
        result = run.summarize({"round": [0, 5, 10, 60], "test_mae_real": [100, 40, 39, 35]})
        self.assertEqual(result["rounds_to_reach_40"], 10)
        self.assertEqual(result["best_mae_round"], 60)
        self.assertAlmostEqual(result["improvement_last_50_pct"], 100 * (39 - 35) / 39)

    def test_no_threshold_crossing_or_50_round_reference_stays_null(self):
        result = run.summarize({"round": [0, 3], "test_mae_real": [100, 40]})
        self.assertIsNone(result["rounds_to_reach_40"])
        self.assertIsNone(result["improvement_last_50_pct"])

    def test_missing_input_logs_exactly_one_failure_without_training(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            config = directory / "config.json"
            output = directory / "runs.jsonl"
            settings = {"run_id": "missing_input", "group": "F", "task": "unused",
                        "data_dir": "unused", "env_file": str(directory / "missing_env.json"),
                        "algorithm": "fedavg", "years": [2017], "group_size": 50,
                        "num_rounds": 3, "proportion": 0.05, "num_steps": 5,
                        "batch_size": 16, "test_batch_size": 32, "eval_interval": 1,
                        "threads": 4, "seed": 0, "machine_idle": False}
            config.write_text(json.dumps({"experiment": settings}), encoding="utf-8")
            with patch.object(run, "run_training") as training, \
                    patch.object(run.MemorySampler, "start"), patch.object(run.MemorySampler, "stop"):
                code = run.main(["--config", str(config), "--runs-file", str(output)])
            self.assertEqual(code, 1)
            training.assert_not_called()
            lines = output.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            record = json.loads(lines[0])
            self.assertEqual(record["status"], "aborted")
            self.assertEqual(record["error_type"], "FileNotFoundError")
            self.assertFalse(record["training_started"])
            self.assertIsNone(record["series"])

    def test_nonfinite_failure_snapshot_remains_strict_json(self):
        snapshot = json_safe({"test_mae_real": [float("nan"), float("inf"), 34.0]})
        self.assertEqual(json.loads(json.dumps(snapshot, allow_nan=False)),
                         {"test_mae_real": [None, None, 34.0]})


if __name__ == "__main__":
    unittest.main()
