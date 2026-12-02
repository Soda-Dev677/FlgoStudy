"""Run the first FedAvg latency benchmark and export its timing evidence.

    .\.venv\Scripts\python.exe -u run_benchmark.py

Uses the existing MNIST task. Virtual time is in simulator units, not seconds.
"""

import argparse
import hashlib
import json
import time
from pathlib import Path

from run_baseline import PROJECT_DIR, export_results


def time_to_target(record, threshold, metric="test_accuracy"):
    """Return the first observed crossing, or explicit nulls if not reached."""
    values = record[metric]
    for index, accuracy in enumerate(values):
        if accuracy >= threshold:
            return {
                "reached": True,
                "evaluation_index": index,
                "round": index * record["option"]["eval_interval"],
                "virtual_time": record["time"][index],
                "wall_clock_seconds": record["benchmark_wall_seconds"][index],
            }
    return {"reached": False, "evaluation_index": None, "round": None,
            "virtual_time": None, "wall_clock_seconds": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/fedavg_mnist_latency.json"))
    args = parser.parse_args()
    config_path = (PROJECT_DIR / args.config).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config["options"]["eval_interval"] != 1:
        raise ValueError("This first benchmark requires evaluation at every round")
    if not 0 <= config["target_accuracy"] <= 1:
        raise ValueError("target_accuracy must be between 0 and 1")
    task_path = PROJECT_DIR / config["task_path"]
    if not (task_path / "info").is_file():
        raise FileNotFoundError("Run the MNIST README config once to create the shared task first")
    info = json.loads((task_path / "info").read_text(encoding="utf-8"))
    if info["num_clients"] != config["num_clients"] or info.get("partitioner") != "iid":
        raise ValueError("This benchmark requires the configured MNIST IID task")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import flgo
    import flgo.algorithm.fedavg as fedavg
    from flgo.experiment.logger.simple_logger import SimpleLogger

    fingerprint = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:8]

    class BenchmarkLogger(SimpleLogger):
        def get_output_name(self, suffix=".json"):
            # Separate from SimpleLogger results; avoid collisions between scenarios.
            return f"fedavg_latency_S{self.option['seed']}_{fingerprint}{suffix}"

        def initialize(self):
            super().initialize()
            self.benchmark_trace = []

        def log_once(self, *log_args, **log_kwargs):
            super().log_once(*log_args, **log_kwargs)
            elapsed = time.perf_counter() - self.benchmark_started
            self.output["benchmark_wall_seconds"].append(elapsed)
            server = self.coordinator
            selected = [int(cid) for cid in getattr(server, "selected_clients", [])]
            received = [int(cid) for cid in getattr(server, "received_clients", [])]
            self.benchmark_trace.append({
                "round": 0 if not self.benchmark_trace else int(server.current_round),
                "virtual_time": int(self.clock.current_time),
                "wall_clock_seconds": elapsed,
                "selected_client_indices": selected,
                "received_client_indices": received,
                "selected_client_latencies": [int(server.clients[cid]._latency) for cid in selected],
            })
            self.info(f"Benchmark wall-clock seconds: {elapsed:.4f}")

    print(f"Config: {config_path}", flush=True)
    print(f"Scenario: {config['scenario_description']}", flush=True)
    runner = flgo.init(str(task_path), fedavg, config["options"], Logger=BenchmarkLogger)
    logger = runner.gv.logger
    latency_profile = [{"client_index": i, "client_id": int(client.id),
                        "latency_virtual_units": int(client._latency)}
                       for i, client in enumerate(runner.clients)]
    logger.benchmark_started = time.perf_counter()
    runner.run()
    elapsed = time.perf_counter() - logger.benchmark_started
    record_path = Path(logger.get_output_path()) / logger.get_output_name()
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if len(record["test_accuracy"]) != config["options"]["num_rounds"] + 1:
        raise RuntimeError("Run ended without a complete per-round result")

    # Standard four curves using the same analyzer as the baseline script.
    export_results(task_path, record_path, config_path, config, elapsed)
    figure_dir = PROJECT_DIR / "evidence" / "images" / config_path.stem
    extra_figures = []
    for x_key, x_label, stem in (
        ("time", "Simulated time (virtual units)", "accuracy_virtual_time"),
        ("benchmark_wall_seconds", "Elapsed training and evaluation time (seconds)", "accuracy_wall_time"),
    ):
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.plot(record[x_key], record["test_accuracy"], marker="o", color="#203f65", label="Test accuracy")
        ax.axhline(config["target_accuracy"], color="#b45309", linestyle="--",
                   label=f"Target: {config['target_accuracy']:.0%}")
        ax.set(xlabel=x_label, ylabel="Test accuracy", ylim=(0, 1),
               title="FedAvg / MNIST IID / 100 clients / fixed response latency U{1,...,5}")
        ax.grid(alpha=0.25)
        ax.legend()
        fig.tight_layout()
        path = figure_dir / f"{stem}.png"
        fig.savefig(path, dpi=200)
        plt.close(fig)
        extra_figures.append(str(path.relative_to(PROJECT_DIR)))

    analysis_dir = task_path / "analysis"
    trace_path = analysis_dir / f"{config_path.stem}_trace.json"
    trace_path.write_text(json.dumps({"client_latency_profile": latency_profile,
                                     "evaluations": logger.benchmark_trace}, indent=2), encoding="utf-8")
    summary_path = analysis_dir / f"{config_path.stem}_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary.update({
        "config_sha256_prefix": fingerprint,
        "task_data_sha256": hashlib.sha256((task_path / "data.json").read_bytes()).hexdigest(),
        "scenario": config["scenario_description"],
        "scenario_options": config["options"],
        "virtual_time_unit": "arbitrary simulator units, not calibrated seconds",
        "final_virtual_time": record["time"][-1],
        "target_metric": config["target_metric"],
        "target_accuracy": config["target_accuracy"],
        "time_to_target": time_to_target(record, config["target_accuracy"], config["target_metric"]),
        "trace": str(trace_path.relative_to(PROJECT_DIR)),
        "criteria_scope": "Initial K1 timing + K10 artifacts; one K3 scenario only. Not a K3 sensitivity study, K4 comparison, or all K1-K10.",
    })
    summary["figures"].extend(extra_figures)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Final simulated time: {summary['final_virtual_time']} virtual units", flush=True)
    print(f"Training wall-clock time: {elapsed:.2f} seconds", flush=True)
    print(f"Time to target: {summary['time_to_target']}", flush=True)
    print(f"Trace: {trace_path}", flush=True)
    print(f"Images: {figure_dir}", flush=True)
    print(f"Summary: {summary_path}", flush=True)


if __name__ == "__main__":
    main()
