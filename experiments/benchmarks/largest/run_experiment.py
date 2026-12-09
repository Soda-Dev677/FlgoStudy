"""Run a validated LargeST task and append metrics, resources and failures to JSONL."""

import argparse
from datetime import datetime
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import platform
import re
import sys
import time
from types import ModuleType
import uuid

from experiments.config import ROOT, load_config
from experiments.recording import append_jsonl
from .inputs import (PACKAGE, PROTOCOL, benchmark_manifest, file_hash, read_json,
                     set_data_environment, validate_caches, validate_data, validate_task)
from .runtime import MemorySampler, RunTimings, classify_error, json_safe


def validate_settings(config):
    settings = config.get("experiment")
    if not isinstance(settings, dict):
        raise ValueError("Config must contain an experiment object.")
    settings = dict(settings)
    defaults = {"learning_rate": 0.01, "optimizer": "Adam", "eval_nodes": 100,
                "aggregation": "other", "sample": "uniform", "gpu": [], "note": "",
                "sim_availability": "IDL", "sim_connectivity": "IDL",
                "sim_completeness": "IDL", "sim_responsiveness": "IDL",
                "mape_min": 10.0, "eval_val": False, "timeout_seconds": None}
    for key, value in defaults.items():
        settings.setdefault(key, value)
    for name in ("run_id", "group", "task", "data_dir", "env_file", "algorithm",
                 "optimizer", "aggregation", "sample", "sim_availability",
                 "sim_connectivity", "sim_completeness", "sim_responsiveness"):
        if not isinstance(settings.get(name), str) or not settings[name].strip():
            raise ValueError(f"experiment.{name} must be a nonempty string.")
    if settings["algorithm"] not in ("fedavg", "fedprox", "scaffold"):
        raise ValueError("Supported synchronous algorithms: fedavg, fedprox, scaffold.")
    for name in ("num_rounds", "group_size", "num_steps", "batch_size",
                 "test_batch_size", "eval_interval", "threads", "eval_nodes"):
        if type(settings.get(name)) is not int or settings[name] <= 0:
            raise ValueError(f"experiment.{name} must be a positive integer.")
    if type(settings.get("seed")) is not int or settings["seed"] < 0:
        raise ValueError("experiment.seed must be a nonnegative integer.")
    for name in ("proportion", "learning_rate", "mape_min"):
        value = settings.get(name)
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"experiment.{name} must be positive and finite.")
    if settings["proportion"] > 1:
        raise ValueError("experiment.proportion must be <= 1.")
    for key in ("machine_idle", "eval_val"):
        if type(settings.get(key)) is not bool:
            raise ValueError(f"Set experiment.{key} explicitly to true or false.")
    if not isinstance(settings["note"], str):
        raise ValueError("experiment.note must be a string.")
    years = settings.get("years")
    if (not isinstance(years, list) or not years or
            any(type(year) is not int or not 1900 <= year <= 2200 for year in years) or
            years != sorted(set(years))):
        raise ValueError("experiment.years must list distinct years in ascending order.")
    if (not isinstance(settings["gpu"], list) or
            any(type(index) is not int or index < 0 for index in settings["gpu"])):
        raise ValueError("experiment.gpu must be a list of nonnegative device indices.")
    timeout = settings["timeout_seconds"]
    if timeout is not None and (type(timeout) not in (float, int) or
                                not math.isfinite(timeout) or timeout <= 0):
        raise ValueError("timeout_seconds must be null or a positive finite number.")
    return settings


def source_manifest(extra_paths=()):
    paths = [PACKAGE / name for name in
             ("config_largest.py", "metrics_logger.py", "run_experiment.py", "setup_flgo.py",
              "inputs.py", "runtime.py")]
    paths += [ROOT / "experiments" / name for name in
              ("config.py", "monitoring.py", "recording.py", "runner.py", "__main__.py")]
    paths += [Path(path).resolve() for path in extra_paths]
    return {str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path): file_hash(path)
            for path in paths}


def source_hash():
    # The exact four-file concatenation requested by Khang, in this order.
    digest = hashlib.sha256()
    names = ("config_largest.py", "metrics_logger.py", "run_experiment.py", "setup_flgo.py")
    for name in names:
        digest.update((PACKAGE / name).read_bytes())
    return digest.hexdigest(), list(names)


def load_environment(path):
    environment = read_json((ROOT / path).resolve())
    for key in ("cpu", "cores_physical", "cores_logical", "ram_gb", "os", "python",
                "torch", "numpy", "flgo", "cuda_available", "collected_at"):
        if key not in environment or environment[key] is None:
            raise ValueError(f"Environment is missing {key}; run collect-env on this machine.")
        if key != "flgo" and str(environment[key]).strip().lower() in ("", "unknown"):
            raise ValueError(f"Environment has unknown {key}; run collect-env again.")
    return environment


def summarize(series):
    rounds = series.get("round", [])
    values = series.get("test_mae_real", [])
    if len(rounds) != len(values):
        raise ValueError("Evaluation round/MAE series lengths differ.")
    pairs = [(r, v) for r, v in zip(rounds, values)
             if type(r) is int and type(v) in (int, float) and math.isfinite(v)]
    result = dict.fromkeys(("final_mae_real", "best_mae_real", "best_mae_round",
                           "rounds_to_reach_40", "improvement_last_50_pct"))
    if not pairs:
        return result
    result["final_mae_real"] = pairs[-1][1]
    result["best_mae_round"], result["best_mae_real"] = min(pairs, key=lambda item: item[1])
    result["rounds_to_reach_40"] = next((r for r, value in pairs if value < 40), None)
    reference = next((value for r, value in pairs if r == pairs[-1][0] - 50), None)
    if reference is not None and reference > 0:
        result["improvement_last_50_pct"] = 100 * (reference - pairs[-1][1]) / reference
    return result


def run_training(settings, data, info, record, timings, command_started):
    import numpy as np
    import torch
    import flgo

    timeout = settings["timeout_seconds"]

    def deadline():
        if timeout is not None and time.perf_counter() - command_started > timeout:
            raise TimeoutError("LargeST cooperative timeout exceeded at a run boundary.")

    actual = {"python": platform.python_version(), "torch": str(torch.__version__),
              "numpy": str(np.__version__), "flgo": str(getattr(flgo, "__version__", "unknown")),
              "python_executable": sys.executable, "flgo_path": str(Path(flgo.__file__).resolve())}
    record["runtime_environment"] = actual
    for key in ("python", "torch", "numpy", "flgo"):
        if actual[key] != record["environment"][key]:
            raise ValueError(f"env.json {key} differs from this interpreter; run collect-env again.")
    set_data_environment(data["directory"], settings["group_size"], settings["eval_nodes"])
    os.environ["LARGEST_MAPE_MIN"] = str(settings["mape_min"])
    os.environ["LARGEST_EVAL_VAL"] = "1" if settings["eval_val"] else "0"
    # Global benchmark arrays/scaler are bound at import. Reuse within one process
    # could silently point at another experiment, so require a fresh console run.
    logger_module = "experiments.benchmarks.largest.metrics_logger"
    if logger_module in sys.modules or info["benchmark"] + ".config" in sys.modules:
        raise ValueError("LargeST benchmark/logger already imported; use a fresh Python process.")
    from .metrics_logger import RealUnitLogger

    torch.set_num_threads(settings["threads"])
    base = importlib.import_module(f"flgo.algorithm.{settings['algorithm']}")
    token = "run_" + re.sub(r"[^a-zA-Z0-9_-]", "_", settings["run_id"])[:24] + "_" + uuid.uuid4().hex
    holder = []
    runner = None
    pending_round_seconds = 0.0
    record["round_attempts"] = []

    class Server(base.Server):
        def iterate(self, *args, **kwargs):
            nonlocal pending_round_seconds
            deadline()
            record["failed_at_round"] = self.current_round
            with timings.measure("round"):
                updated = super().iterate(*args, **kwargs)
            elapsed = timings.seconds_per_round_list.pop()
            success = updated is True or updated is None
            record["round_attempts"].append({"round": self.current_round,
                                              "seconds": elapsed, "updated": success,
                                              "selected_clients": len(getattr(self, "selected_clients", []))})
            pending_round_seconds += elapsed
            if success:
                timings.seconds_per_round_list.append(pending_round_seconds)
                pending_round_seconds = 0.0
            deadline()
            return updated

    class Client(base.Client):
        pass

    class MeasuredLogger(RealUnitLogger):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            holder.append(self)

        def get_output_name(self, suffix=".json"):
            return token + suffix

        def log_once(self, *args, **kwargs):
            deadline()
            record["failed_at_round"] = 0 if self.current_round < 0 else self.current_round
            with timings.measure("eval"):
                super().log_once(*args, **kwargs)
                self.output["round"].append(0 if self.current_round < 0 else self.current_round)
                # Nonfinite metrics fail this run; the failure snapshot replaces
                # them with null so the JSONL row remains valid JSON.
                json.dumps(dict(self.output), allow_nan=False)
            deadline()

    algorithm = ModuleType(base.__name__)
    algorithm.Server, algorithm.Client = Server, Client
    options = {key: settings[key] for key in
               ("num_rounds", "proportion", "num_steps", "batch_size", "learning_rate",
                "optimizer", "test_batch_size", "eval_interval", "seed", "gpu", "sample")}
    options.update(torch_num_threads=settings["threads"], aggregate=settings["aggregation"],
                   train_holdout=0.0, test_holdout=0.0, log_file=True, num_parallels=1,
                   num_workers=0, early_stop=-1, dataseed=0, lr_scheduler="-1")
    for key in ("availability", "connectivity", "completeness", "responsiveness"):
        options[key] = settings[f"sim_{key}"]
    run_started = None
    try:
        deadline()
        with timings.measure("init"):
            cfg = importlib.import_module(info["benchmark"] + ".config")
            if (Path(cfg.DATA_DIR).resolve() != data["directory"] or
                    cfg.GROUP_SIZE != settings["group_size"] or
                    len(cfg.GROUPS) != record["n_clients"] or
                    tuple(cfg.DATA.shape) != tuple(data["shape"]) or
                    cfg.SCALER_MEAN != data["metadata"]["scaler_mean"] or
                    cfg.SCALER_STD != data["metadata"]["scaler_std"] or
                    not np.array_equal(cfg.IDX_TRAIN, data["indices"]["train"]) or
                    not np.array_equal(cfg.IDX_VAL, data["indices"]["val"]) or
                    not np.array_equal(cfg.IDX_TEST, data["indices"]["test"])):
                raise ValueError("Imported benchmark disagrees with the validated data/task.")
            runner = flgo.init(record["task"], algorithm, options, Logger=MeasuredLogger)
        if len(runner.clients) != record["n_clients"] or any(
                len(client.train_data) != record["n_train"] for client in runner.clients):
            raise ValueError("Loaded FLGo clients do not match the validated task.")
        record["model_params"] = sum(parameter.numel() for parameter in runner.model.parameters())
        record["resolved_options"] = dict(runner.option)
        record["algorithm_parameters"] = dict(runner.algo_para)
        record["protocol"] = dict(PROTOCOL)
        record["aggregation"] = runner.aggregation_option
        record["sample"] = runner.sample_option
        record["clients_per_round"] = (runner.num_clients if "full" in runner.sample_option else
                                         max(int(runner.num_clients * runner.proportion), 1))
        record["clients_per_round_scope"] = "nominal before availability/connectivity; actual selected counts in round_attempts"
        extra_sources = [base.__file__, flgo.__file__, Path(flgo.__file__).parent / "algorithm/fedbase.py",
                         Path(flgo.__file__).parent / "utils/fflow.py"]
        benchmark_dir = Path(cfg.__file__).parent
        extra_sources.extend(benchmark_dir / name for name in benchmark_manifest(info["benchmark"]))
        record["source_manifest"] = source_manifest(extra_sources)
        deadline()
        record["training_started"] = True
        run_started = time.perf_counter()
        runner.run()
        if len(timings.seconds_per_round_list) != settings["num_rounds"]:
            raise RuntimeError("FLGo stopped before completing the requested number of rounds.")
        record["failed_at_round"] = None
    finally:
        record["uncompleted_round_seconds"] = pending_round_seconds
        if run_started is not None:
            record["run_seconds"] = time.perf_counter() - run_started
        if holder:
            logger = holder[-1]
            path = Path(logger.get_output_path()) / logger.get_output_name()
            record["flgo_record_path"] = str(path)
            record["flgo_log_path"] = getattr(logger, "log_path", None)
            # Preserve the precise file written by FLGo on success, or an
            # in-memory partial snapshot on failure. Never pick the newest glob.
            if sys.exc_info()[0] is None and path.is_file():
                record["series"] = read_json(path)
            else:
                record["series"] = json_safe(dict(logger.output))
                partial_path = path.with_suffix(".partial.json")
                partial_path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    with partial_path.open("x", encoding="utf-8") as stream:
                        json.dump(record["series"], stream, ensure_ascii=False, allow_nan=False)
                    record["partial_record_path"] = str(partial_path)
                except (OSError, ValueError, TypeError) as error:
                    record["snapshot_error"] = f"{type(error).__name__}: {error}"
            if sys.exc_info()[0] is None and not path.is_file():
                raise OSError("FLGo did not save the expected record file.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/largest.json"))
    parser.add_argument("--runs-file", type=Path, default=Path("tasks/largest/runs.jsonl"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-config", action="store_true", help="Validate config only; no data or FLGo imports.")
    mode.add_argument("--check-inputs", action="store_true", help="Validate data/task/environment; do not train.")
    for name in ("run-id", "group", "task", "data-dir", "env-file", "algorithm", "optimizer", "note"):
        parser.add_argument("--" + name)
    for flag, dest in (("rounds", "num_rounds"), ("num-steps", "num_steps"),
                       ("batch-size", "batch_size"), ("test-batch-size", "test_batch_size"),
                       ("eval-interval", "eval_interval"), ("group-size", "group_size"),
                       ("eval-nodes", "eval_nodes"), ("threads", "threads"), ("seed", "seed")):
        parser.add_argument("--" + flag, dest=dest, type=int)
    parser.add_argument("--proportion", type=float)
    parser.add_argument("--lr", dest="learning_rate", type=float)
    parser.add_argument("--years", nargs="+", type=int)
    parser.add_argument("--timeout-seconds", type=float)
    parser.add_argument("--machine-idle", choices=("true", "false"))
    args = parser.parse_args(argv)
    destination = (ROOT / args.runs_file).resolve()
    started = time.perf_counter()
    sampler, timings = MemorySampler(), RunTimings()
    record = {"schema_version": 2, "implementation": "flgo_adapter",
              "mode": "config_check" if args.check_config else "input_check" if args.check_inputs else "experiment",
              "timestamp_start": datetime.now().astimezone().isoformat(timespec="seconds"),
              "config_path": str((ROOT / args.config).resolve()),
              "training_started": False, "input_checks_completed": False,
              "series": None, "environment": None, "failed_at_round": None,
              "status": "aborted", "error_type": None, "error_message": None}
    for key in ("run_id", "group", "note", "code_hash", "years", "n_sensors_raw", "n_sensors_kept",
                "scaler_mean", "scaler_std", "n_train", "n_val", "n_test", "n_clients", "group_size",
                "partition_key", "client_size_min", "client_size_max", "algorithm", "num_rounds",
                "proportion", "clients_per_round", "num_steps", "batch_size", "learning_rate", "optimizer",
                "seed", "eval_interval", "test_batch_size", "aggregation", "model_params",
                "sim_availability", "sim_connectivity", "sim_completeness", "sim_responsiveness",
                "task_gen_seconds", "data_json_bytes", "disk_task_bytes", "run_seconds"):
        record[key] = None
    exit_code = 1
    try:
        if Path.cwd().resolve() != ROOT:
            raise ValueError(f"Run this command from {ROOT}.")
        _, config = load_config(args.config)
        settings = dict(config.get("experiment", {}))
        overrides = {key: value for key, value in vars(args).items()
                     if key not in ("config", "runs_file", "check_config", "check_inputs") and value is not None}
        if "machine_idle" in overrides:
            overrides["machine_idle"] = overrides["machine_idle"] == "true"
        settings.update(overrides)
        config = dict(config, experiment=settings)
        record["config"] = config
        settings = validate_settings(config)
        record.update({key: settings[key] for key in record.keys() & settings.keys()})
        record["machine_idle"] = settings["machine_idle"]
        record["torch_num_threads"] = settings["threads"]
        record["code_hash"], record["code_hash_sources"] = source_hash()
        record["source_manifest"] = source_manifest()
        record["code_hash_scope"] = "SHA256 of four named source files concatenated in code_hash_sources order; source_manifest covers helpers and loaded benchmark/framework"
        sampler.start()
        if args.check_config:
            print("Config structure OK. Data, task, environment and training NOT checked.")
        else:
            record["task"] = str((ROOT / settings["task"]).resolve())
            record["environment"] = load_environment(settings["env_file"])
            data = validate_data(Path(settings["data_dir"]), settings["years"])
            record.update(data["metadata"])
            record["data_dir"] = str(data["directory"])
            record["data_fingerprint"] = data["fingerprint"]
            record["data_sources"] = data["hashes"]
            info, clients = validate_task(Path(record["task"]), data, settings["group_size"], settings["eval_nodes"])
            validate_caches(data, settings["eval_nodes"])
            record.update(n_clients=clients, partition_key="index", client_size_min=record["n_train"],
                          client_size_max=record["n_train"], client_size_mean=record["n_train"],
                          n_eval_sensors=min(settings["eval_nodes"], record["n_sensors_kept"]))
            task = Path(record["task"])
            stats = read_json(task / "gen_stats.json")
            seconds = stats.get("task_gen_seconds")
            if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
                raise ValueError("Invalid task_gen_seconds in gen_stats.json.")
            record["task_gen_seconds"] = seconds
            record["data_json_bytes"] = (task / "data.json").stat().st_size
            if stats.get("data_json_bytes") != record["data_json_bytes"]:
                raise ValueError("gen_stats.json data_json_bytes does not match task.")
            record["disk_task_bytes"] = sum(path.stat().st_size for path in task.rglob("*") if path.is_file())
            record["disk_task_scope"] = "all files under task before this run, including previous logs/records"
            record["input_checks_completed"] = True
            if args.check_inputs:
                print("Input checks OK. No FLGo initialization or training performed.")
            else:
                run_training(settings, data, info, record, timings, started)
        record["status"] = "ok"
        exit_code = 0
    except BaseException as error:
        record.update(status=classify_error(error, record["training_started"]),
                      error_type=type(error).__name__, error_message=str(error))
        print(f"LargeST runner: {error}", file=sys.stderr)
        exit_code = 130 if isinstance(error, KeyboardInterrupt) else 1
    finally:
        sampler.stop()
        elapsed = time.perf_counter() - started
        durations = timings.seconds_per_round_list
        record.update(timestamp_end=datetime.now().astimezone().isoformat(timespec="seconds"),
                      total_seconds=elapsed, init_seconds=timings.init_seconds,
                      train_seconds=(sum(durations) + record.get("uncompleted_round_seconds", 0.0) +
                                     (timings.failed_phase["elapsed_seconds"]
                                      if timings.failed_phase and timings.failed_phase["name"] == "round" else 0.0))
                      if record["training_started"] else None,
                      eval_seconds=(sum(timings.eval_seconds_list) +
                                    (timings.failed_phase["elapsed_seconds"]
                                     if timings.failed_phase and timings.failed_phase["name"] == "eval" else 0.0))
                      if timings.eval_seconds_list or (timings.failed_phase and
                                                      timings.failed_phase["name"] == "eval") else None,
                      seconds_per_round_list=durations, eval_seconds_list=timings.eval_seconds_list,
                      failed_phase=timings.failed_phase,
                      peak_ram_mb=sampler.peak / 1_000_000 if sampler.peak is not None else None,
                      memory_samples=sampler.samples, memory_errors=sampler.errors,
                      memory_scope="this process RSS sampled every 2s plus start/end, including preflight/import/init; MB=10^6 bytes",
                      timing_scope="total_seconds=whole command; init=benchmark import+flgo.init; rounds=iterate calls incl retries, excluding eval; run_seconds=runner.run wall time")
        record.update(summarize({}))
        if durations:
            # stdlib quantiles with NumPy-style linear interpolation, also for one round.
            ordered = sorted(durations)
            for label, fraction in (("median", 0.5), ("p25", 0.25), ("p75", 0.75)):
                position = (len(ordered) - 1) * fraction
                lo, hi = math.floor(position), math.ceil(position)
                record[f"seconds_per_round_{label}"] = ordered[lo] + (ordered[hi] - ordered[lo]) * (position - lo)
        else:
            for label in ("median", "p25", "p75"):
                record[f"seconds_per_round_{label}"] = None
        if record["series"] is not None:
            try:
                record.update(summarize(record["series"]))
            except (ValueError, TypeError) as error:
                record["summary_error"] = str(error)
                if record["status"] == "ok":
                    record.update(status="crash", error_type=type(error).__name__, error_message=str(error))
                    exit_code = 1
        try:
            append_jsonl(destination, json_safe(record))
        except (OSError, ValueError, TypeError) as error:
            print(f"Could not save run record to {destination}: {error}", file=sys.stderr)
            return 1
        print(f"Recorded {record['mode']} / {record['status']}: {destination}")
    return exit_code
