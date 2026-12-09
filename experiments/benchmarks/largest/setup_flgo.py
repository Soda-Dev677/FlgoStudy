"""Create a LargeST forecasting benchmark and an immutable, identified task."""

import argparse
from datetime import datetime
from pathlib import Path
import re
import sys
import time

from experiments.config import ROOT, load_config
from experiments.recording import append_jsonl, save_json
from .inputs import (PACKAGE, PROTOCOL, benchmark_manifest, file_hash, set_data_environment,
                     validate_caches, validate_data, validate_task)
from .runtime import MemorySampler, classify_error, json_safe


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/largest.json"))
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--years", nargs="+", type=int)
    parser.add_argument("--bmk-name")
    parser.add_argument("--task-path", type=Path)
    parser.add_argument("--group-size", type=int)
    args = parser.parse_args(argv)
    sampler = MemorySampler()
    record = {"mode": "task_setup", "status": "aborted", "error_type": None,
              "error_message": None, "timestamp_start": datetime.now().astimezone().isoformat()}
    started = time.perf_counter()
    exit_code = 1
    task = None
    task_started = None
    try:
        if Path.cwd().resolve() != ROOT:
            raise ValueError(f"Run this command from {ROOT}.")
        _, config = load_config(args.config)
        settings = config["experiment"]
        years = args.years or settings["years"]
        if (not isinstance(years, list) or not years or
                any(type(year) is not int or not 1900 <= year <= 2200 for year in years) or
                len(set(years)) != len(years)):
            raise ValueError("Provide distinct integer years.")
        years = sorted(years)
        size = args.group_size if args.group_size is not None else settings["group_size"]
        if type(size) is not int or size <= 0:
            raise ValueError("group_size must be a positive integer.")
        tag = str(years[0]) if len(years) == 1 else f"{years[0] % 100:02d}{years[-1] % 100:02d}"
        name = args.bmk_name or f"largest_ca_{tag}_g{size}"
        if not re.fullmatch(rf"largest_ca_{tag}_g{size}(?:_[a-z0-9_]+)?", name):
            raise ValueError(f"Benchmark name must encode years/group size: largest_ca_{tag}_g{size}.")
        task = (ROOT / (args.task_path or Path("tasks") / f"task_ca_{tag}_g{size}")).resolve()
        if not task.is_relative_to((ROOT / "tasks").resolve()) or task == ROOT / "tasks":
            raise ValueError("New task directories must be inside tasks/.")
        if task.exists():
            raise FileExistsError(f"Task already exists; choose a new --task-path: {task}")
        eval_nodes = settings.get("eval_nodes", 100)
        if type(eval_nodes) is not int or eval_nodes <= 0:
            raise ValueError("eval_nodes must be a positive integer.")
        seed = settings.get("seed", 0)
        threads = settings.get("threads", 4)
        if type(seed) is not int or seed < 0 or type(threads) is not int or threads < 1:
            raise ValueError("Invalid seed/threads.")
        data = validate_data(args.data_dir or Path(settings["data_dir"]), years)
        if years == list(range(2017, 2022)) and data["metadata"]["n_sensors_kept"] < 7000:
            count = data["metadata"]["n_sensors_kept"]
            decision = "stop Y5 (<5000)" if count < 5000 else "review with Khang (5000-6999)"
            raise ValueError(f"Y5 has {count} common sensors: {decision}; task generation stopped.")
        if data["metadata"]["n_train"] < 3:
            raise ValueError("Deconcat min_vol=3 requires at least 3 training anchors.")
        validate_caches(data, eval_nodes)
        set_data_environment(data["directory"], size, eval_nodes)
        record.update(data_dir=str(data["directory"]), task=str(task), benchmark=name,
                      group_size=size, years=years, data_fingerprint=data["fingerprint"])
        sampler.start()
        import flgo
        import torch
        import flgo.benchmark.partition as partition

        torch.set_num_threads(threads)
        destination = PACKAGE / "generated"
        benchmark_dir = destination / name
        module = f"experiments.benchmarks.largest.generated.{name}"
        source = PACKAGE / "config_largest.py"
        if benchmark_dir.exists():
            # Never overwrite a benchmark used by an earlier task.
            template = Path(flgo.__file__).resolve().parent / "benchmark/toolkits/series/forecasting/temp"
            expected = {filename: file_hash(source if filename == "config.py" else template / filename)
                        for filename in ("__init__.py", "config.py", "core.py", "model/default_model.py")}
            if benchmark_manifest(module) != expected:
                raise ValueError("Existing benchmark source differs; use a new --bmk-name suffix.")
        else:
            flgo.gen_benchmark_from_file(name, str(source), target_path=str(destination),
                                         data_type="series", task_type="forecasting", overwrite=False)
        task.parent.mkdir(parents=True, exist_ok=True)
        task_started = time.perf_counter()
        try:
            flgo.gen_task({"benchmark": module,
                           "partitioner": {"name": partition.DeconcatPartitioner,
                                           "para": {"num_clients": -1, "min_vol": 3}}},
                          task_path=str(task), seed=seed, overwrite=False)
        finally:
            record["task_gen_seconds"] = time.perf_counter() - task_started
        if not (task / "data.json").is_file() or not (task / "info").is_file():
            raise RuntimeError("FLGo did not produce a complete task; see console output.")
        manifest = {"schema_version": 1, "benchmark": module, "protocol": PROTOCOL,
                    "group_size": size, "eval_nodes": eval_nodes,
                    "data_dir": str(data["directory"]), "data_fingerprint": data["fingerprint"],
                    "data_sources": data["hashes"], "benchmark_sources": benchmark_manifest(module),
                    "years": years, "seed": seed, "created_at": record["timestamp_start"]}
        save_json(task / "largest_manifest.json", manifest)
        _, clients = validate_task(task, data, size, eval_nodes)
        sampler.stop()
        stats = {"task_gen_seconds": record["task_gen_seconds"],
                 "data_json_bytes": (task / "data.json").stat().st_size,
                 "peak_ram_mb": sampler.peak / 1_000_000 if sampler.peak is not None else None,
                 "memory_errors": sampler.errors,
                 "memory_scope": "process RSS sampled every 2s, benchmark import through task validation"}
        save_json(task / "gen_stats.json", stats)
        record.update(stats, status="ok", n_clients=clients, benchmark_module=module)
        print(f"Created {module}; task {task}; {clients} clients.")
        exit_code = 0
    except BaseException as error:
        record.update(status=classify_error(error), error_type=type(error).__name__, error_message=str(error))
        print(f"LargeST setup: {error}", file=sys.stderr)
        exit_code = 130 if isinstance(error, KeyboardInterrupt) else 1
    finally:
        sampler.stop()
        record.update(timestamp_end=datetime.now().astimezone().isoformat(),
                      total_seconds=time.perf_counter() - started,
                      peak_ram_mb=sampler.peak / 1_000_000 if sampler.peak is not None else None,
                      memory_errors=sampler.errors)
        try:
            append_jsonl(ROOT / "tasks/largest/setup_runs.jsonl", json_safe(record))
        except (OSError, ValueError, TypeError) as error:
            print(f"Could not save setup record: {error}", file=sys.stderr)
            return 1
    return exit_code
