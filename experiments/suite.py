"""Run the local MNIST scenario grid for Bao's K1-K10 evaluation framework.

Existing comparison/repeats artifacts are never overwritten. Run --smoke first.
Completed cases can be resumed only when their saved protocol matches exactly.
"""

import argparse
import copy
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from experiments.config import ROOT, load_config
from experiments.recording import save_json

SUITE = ROOT / "tasks/mnist_iid_100clients_readme/bao_benchmark"
ALGORITHMS = ("fedavg", "fedasync", "fedbuff")
SCENARIOS = {
    "baseline": {},
    "delay_x3": {"latency_scale": 3},
    "availability_50": {"availability_probability": 0.5},
    "dropout_20": {"dropout_probability": 0.2},
    "combined": {"latency_scale": 3, "availability_probability": 0.5, "dropout_probability": 0.2},
    "concurrency_5": {"concurrency": 5},
    "concurrency_40": {"concurrency": 40},
}


def verify_sources(summary, key):
    """Reject moved/changed harnesses without rewriting historical artifacts."""
    for name, digest in summary.get("source_manifest", {}).items():
        source = ROOT / name
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise RuntimeError(
                f"Source changed or moved since saved run: {key}, {name}. "
                "Preserve historical artifacts; use --output-dir with a fresh directory."
            )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/mnist_async_comparison.json"))
    parser.add_argument("--output-dir", type=Path, help="Fresh suite directory inside the repository")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3])
    args = parser.parse_args(argv)
    _, base = load_config(args.config)
    cases = [(s, seed, a) for s in SCENARIOS for seed in args.seeds for a in ALGORITHMS]
    if args.smoke:
        cases = [("combined", 0, a) for a in ALGORITHMS]
    else:
        cases += [("reproduce_baseline", 0, a) for a in ALGORITHMS]
    folder = SUITE / ("smoke" if args.smoke else "full")
    if args.output_dir is not None:
        folder = (ROOT / args.output_dir).resolve()
        folder.relative_to(ROOT)
    # Check source compatibility before writing plan/config/status files.
    for scenario, seed, algorithm in cases:
        key = f"{scenario}/seed_{seed}/{algorithm}"
        summary_path = folder / key / "summary.json"
        if summary_path.is_file():
            verify_sources(json.loads(summary_path.read_text()), key)
    folder.mkdir(parents=True, exist_ok=True)
    progress = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "total": len(cases), "completed": [], "failed": []}
    save_json(folder / "plan.json", {"scenarios": SCENARIOS, "seeds": args.seeds, "algorithms": ALGORITHMS,
        "budget": 40 if args.smoke else 400, "reproducibility": "Same machine same seed rerun; independent reproduction not claimed",
        "scope": "MNIST IID fixed 100-client split, native aggregation with dropout slot-release adapter, sequential single-GPU execution. K7 external ground truth unavailable."})
    for index, (scenario, seed, algorithm) in enumerate(cases, 1):
        config = copy.deepcopy(base)
        config.update({"latency_scale": 1, "concurrency": 20, "availability_probability": 1.0,
            "dropout_probability": 0.0, "maximum_virtual_time": 10000, "maximum_wall_seconds": 900,
            "measure_resources": True, "measure_group_performance": True,
            "simulator_seed": 2026 + seed, "client_job_budget": 40 if args.smoke else 400})
        config.update(SCENARIOS.get(scenario, {}))
        config["options"].update({"seed": seed, "no_log_console": True, "no_tqdm": True,
                                   "proportion": config["concurrency"]/100})
        config["protocol"] = "Equal completed training jobs, retry failed dispatches, fixed data, measured host execution and virtual time; pre-training dropout and native aggregation with slot release."
        run_dir = folder / scenario / f"seed_{seed}" / algorithm
        config_path = folder / "configs" / f"{scenario}_seed_{seed}_{algorithm}.json"
        save_json(config_path, config)
        key = f"{scenario}/seed_{seed}/{algorithm}"
        summary_path = run_dir / "summary.json"
        if summary_path.exists():
            saved = json.loads(summary_path.read_text())
            if saved["protocol"] != config:
                raise RuntimeError(f"Saved protocol differs: {key}")
            verify_sources(saved, key)
            progress["completed"].append(key)
            print(f"[{index}/{len(cases)}] verified existing {key}", flush=True)
            continue
        progress["running"] = key
        save_json(folder / "status.json", progress)
        print(f"[{index}/{len(cases)}] RUN {key}", flush=True)
        console = folder / "console" / f"{scenario}_seed_{seed}_{algorithm}.log"
        console.parent.mkdir(exist_ok=True)
        started = time.perf_counter()
        with console.open("w", encoding="utf-8") as out:
            result = subprocess.run([sys.executable, "-u", "-m", "experiments", "compare",
                "--algorithm", algorithm, "--config", str(config_path), "--output-dir", str(run_dir)],
                cwd=ROOT, stdout=out, stderr=subprocess.STDOUT, timeout=1000)
        if result.returncode:
            progress["failed"].append(key)
            save_json(folder / "status.json", progress)
            print(console.read_text(encoding="utf-8")[-5000:], flush=True)
            raise RuntimeError(f"Run failed: {key}, see {console}")
        progress["completed"].append(key)
        print(f"[{index}/{len(cases)}] DONE {key}, {time.perf_counter()-started:.1f}s", flush=True)
        save_json(folder / "status.json", progress)
    progress["running"] = None
    progress["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    save_json(folder / "status.json", progress)
    print("SUITE COMPLETE", flush=True)


if __name__ == "__main__":
    main()
