r"""Run one native FLGo algorithm with the shared MNIST work budget.

.\.venv\Scripts\python.exe -u run_comparison.py --algorithm fedavg
Repeat sequentially with fedasync and fedbuff. No LargeST integration here.
"""

import argparse
import hashlib
import importlib
import json
import os
import platform
import subprocess
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=lambda x: x.item()), encoding="utf-8")


def first_hit(record, metric, threshold):
    for i, value in enumerate(record[metric]):
        if value >= threshold:
            return {key: record[key][i] for key in
                    ("time", "wall_seconds", "received_updates", "applied_updates", "aggregation_count")}
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--algorithm", choices=("fedavg", "fedasync", "fedbuff"), required=True)
    parser.add_argument("--config", type=Path, default=Path("configs/mnist_async_comparison.json"))
    parser.add_argument("--budget", type=int, help="Override for a smoke test; final results use the config budget")
    parser.add_argument("--seed", type=int, help="Run a repeat seed in an isolated output directory")
    args = parser.parse_args()
    config_path = (ROOT / args.config).resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if args.seed is not None:
        config["options"]["seed"] = args.seed
    budget = args.budget or config["client_job_budget"]
    if budget <= 0:
        raise ValueError("The client-job budget must be positive")
    task = ROOT / config["task_path"]
    profile = json.loads((ROOT / config["latency_profile_source"]).read_text())["client_latency_profile"]
    profile.sort(key=lambda row: row["client_index"])
    info = json.loads((task / "info").read_text())
    if info["num_clients"] != config["num_clients"] or len(profile) != config["num_clients"]:
        raise ValueError("Task or latency profile does not match protocol")
    run_dir = task / "comparison" / args.algorithm
    if args.seed is not None:
        run_dir = task / "comparison" / "repeats" / f"seed_{args.seed}" / args.algorithm
        if run_dir.exists() and any(run_dir.iterdir()):
            raise FileExistsError(f"Refusing to overwrite existing repeat output: {run_dir}")
    (run_dir / "log").mkdir(parents=True, exist_ok=True)
    if args.seed is None:
        figure_dir = ROOT / "evidence" / "images" / "mnist_async_comparison" / args.algorithm
        figure_dir.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    import numpy as np
    import torch
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import flgo
    from flgo.experiment.logger.simple_logger import SimpleLogger
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    native = importlib.import_module("flgo.algorithm." + args.algorithm)

    class Server(native.Server):
        def __init__(self, option):
            super().__init__(option)
            self.jobs_dispatched = 0
            self.updates_received = 0
            self.updates_applied = 0
            self.aggregations = 0
            self.dispatches = []
            self.arrivals = []
            self.applications = []
            self._pending = []
            self._active_jobs = {}
            self._last_arrivals = []
            self.peak_inflight = 0

        def sample(self):
            remaining = budget - self.jobs_dispatched
            if remaining <= 0:
                return []
            # Keep the native sampling rule; FLGo's outer availability wrapper
            # filters busy clients after this method returns.
            return super().sample()[:remaining]

        def communicate(self, selected_clients, mtype=0, asynchronous=False):
            for cid in selected_clients:
                cid = int(cid)
                if cid in self._active_jobs:
                    raise RuntimeError("A busy client was dispatched twice")
                job = {"job_id": self.jobs_dispatched, "client_index": cid,
                       "sent_version": int(self.current_round),
                       "sent_virtual_time": int(self.gv.clock.current_time),
                       "latency": int(self.clients[cid]._latency)}
                self._active_jobs[cid] = job
                self.dispatches.append(dict(job))
                self.jobs_dispatched += 1
            self.peak_inflight = max(self.peak_inflight, len(self._active_jobs))
            packages = super().communicate(selected_clients, mtype, asynchronous)
            self._last_arrivals = []
            for cid, model in zip(packages.get("__cid", []), packages.get("model", [])):
                cid = int(cid)
                job = self._active_jobs.pop(cid)
                version = int(getattr(model, "_round", job["sent_version"]))
                if version != job["sent_version"]:
                    raise RuntimeError("Native model version differs from dispatch trace")
                arrival = {**job, "received_version": int(self.current_round),
                           "received_virtual_time": int(self.gv.clock.current_time),
                           "staleness_on_arrival": int(self.current_round) - version}
                self.arrivals.append(arrival)
                self._last_arrivals.append(arrival)
                self.updates_received += 1
            if args.algorithm == "fedavg":
                self._apply_trace(self._last_arrivals)
            return packages

        def _apply_trace(self, arrivals):
            for arrival in arrivals:
                self.applications.append({**arrival, "applied_version": int(self.current_round),
                                          "applied_virtual_time": int(self.gv.clock.current_time),
                                          "staleness_on_apply": int(self.current_round) - arrival["sent_version"]})
            self.updates_applied += len(arrivals)

        def package_handler(self, packages):
            self._pending.extend(self._last_arrivals)
            updated = super().package_handler(packages)
            if updated:
                self._apply_trace(self._pending)
                self._pending = []
            return updated

    class Client(native.Client):
        def train(self, model):
            result = super().train(model)
            self.comparison_jobs = getattr(self, "comparison_jobs", 0) + 1
            self.comparison_steps = getattr(self, "comparison_steps", 0) + int(self.num_steps)
            return result

    algorithm = types.ModuleType(args.algorithm)
    algorithm.Server = Server
    algorithm.Client = Client

    class ComparisonLogger(SimpleLogger):
        def get_output_name(self, suffix=".json"):
            return "comparison_" + args.algorithm + suffix

        def get_output_path(self):
            return str(run_dir)

        def get_log_path(self):
            return str(run_dir / "log")

        def log_once(self, *a, **kw):
            super().log_once(*a, **kw)
            server = self.coordinator
            for key, value in {"wall_seconds": time.perf_counter() - self.started,
                               "received_updates": server.updates_received,
                               "applied_updates": server.updates_applied,
                               "aggregation_count": server.aggregations}.items():
                self.output[key].append(value)
            self.info(f"Work budget: received={server.updates_received}/{budget}, applied={server.updates_applied}, aggregations={server.aggregations}")

    print(f"Protocol: {config_path}; algorithm={args.algorithm}; client-job budget={budget}", flush=True)
    runner = flgo.init(str(task), algorithm, config["options"], Logger=ComparisonLogger)
    simulator = runner.gv.simulator
    for row, client in zip(profile, runner.clients):
        if int(client.id) != row["client_id"]:
            raise ValueError("Client IDs differ from frozen profile")
    simulator.set_variable(simulator.all_clients, "latency", [row["latency_virtual_units"] for row in profile])
    for client, row in zip(runner.clients, profile):
        client._latency = row["latency_virtual_units"]
    logger = runner.gv.logger
    logger.started = time.perf_counter()
    logger.log_once()
    next_evaluation = config["evaluation_every_received_updates"]
    # This reproduces BasicServer.run's clock/iterate/version loop, replacing
    # aggregation-round stopping with the common client-work budget.
    while runner.updates_received < budget:
        if runner.gv.clock.current_time >= config["maximum_virtual_time"]:
            raise RuntimeError("Virtual-time safety guard reached before draining the budget")
        runner.gv.clock.step()
        updated = runner.iterate()
        if updated is True or updated is None:
            runner.aggregations += 1
            if runner.updates_received >= next_evaluation:
                logger.log_once()
                next_evaluation = ((runner.updates_received // config["evaluation_every_received_updates"]) + 1) * config["evaluation_every_received_updates"]
            runner.current_round += 1
            runner.global_lr_scheduler(runner.current_round)
    # Native FedBuff may leave a partial buffer. Evaluate that final state but
    # do not force an extra aggregation or claim those updates were applied.
    if logger.output["received_updates"][-1] != runner.updates_received:
        logger.log_once()
    elapsed = time.perf_counter() - logger.started
    logger.save_output_as_json()
    record_path = run_dir / logger.get_output_name()
    record = json.loads(record_path.read_text())
    jobs = sum(getattr(client, "comparison_jobs", 0) for client in runner.clients)
    local_steps = sum(getattr(client, "comparison_steps", 0) for client in runner.clients)
    if jobs != budget or runner.jobs_dispatched != budget or runner.updates_received != budget:
        raise RuntimeError("Dispatched, trained and received work budgets differ")
    if runner._active_jobs or runner.peak_inflight > 20:
        raise RuntimeError("In-flight jobs remain or concurrency limit was exceeded")

    figures = []
    if args.seed is None:
        for x_key, x_label, y_key, y_label, name in (
            ("time", "Simulated time (virtual units)", "test_accuracy", "Test accuracy", "accuracy_virtual_time"),
            ("wall_seconds", "Actual simulator execution time (seconds)", "test_accuracy", "Test accuracy", "accuracy_wall_time"),
            ("received_updates", "Completed client training jobs", "test_accuracy", "Test accuracy", "accuracy_work"),
            ("received_updates", "Completed client training jobs", "test_loss", "Test loss", "loss_work"),
        ):
            fig, ax = plt.subplots(figsize=(9, 5))
            ax.plot(record[x_key], record[y_key], marker="o", color="#203f65")
            if y_key.endswith("accuracy"):
                ax.axhline(config["target_accuracy"], linestyle="--", color="#b45309", label="90% target")
                ax.set_ylim(0, 1)
                ax.legend()
            ax.set(xlabel=x_label, ylabel=y_label, title=f"{args.algorithm} / MNIST IID / {budget} client jobs / fixed latency profile")
            ax.grid(alpha=0.25)
            fig.tight_layout()
            path = figure_dir / f"{name}.png"
            fig.savefig(path, dpi=200)
            plt.close(fig)
            figures.append(str(path.relative_to(ROOT)))
    on_arrival = [row["staleness_on_arrival"] for row in runner.arrivals]
    on_apply = [row["staleness_on_apply"] for row in runner.applications]
    if args.seed is None and args.algorithm != "fedavg":
        fig, ax = plt.subplots(figsize=(9, 5))
        ax.hist(on_apply, bins=np.arange(max(on_apply, default=0) + 2) - .5, color="#203f65")
        ax.set(xlabel="Model-version gap at application", ylabel="Client updates", title=f"{args.algorithm}: applied-update staleness")
        fig.tight_layout()
        path = figure_dir / "staleness.png"
        fig.savefig(path, dpi=200)
        plt.close(fig)
        figures.append(str(path.relative_to(ROOT)))
    trace_path = run_dir / "trace.json"
    save_json(trace_path, {"client_latency_profile": profile, "dispatches": runner.dispatches,
                           "arrivals": runner.arrivals, "applications": runner.applications})
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True)
    summary = {
        "algorithm": args.algorithm, "client_job_budget": budget,
        "seed": config["options"]["seed"],
        "client_jobs_trained": jobs, "local_optimizer_steps": local_steps,
        "updates_received": runner.updates_received, "updates_applied": runner.updates_applied,
        "updates_unapplied_in_buffer": len(getattr(runner, "buffer", [])),
        "aggregation_count": runner.aggregations, "peak_inflight": runner.peak_inflight,
        "final_test_accuracy": record["test_accuracy"][-1], "final_test_loss": record["test_loss"][-1],
        "final_val_accuracy": record["val_accuracy"][-1], "final_val_loss": record["val_loss"][-1],
        "virtual_time": record["time"][-1], "wall_seconds": elapsed,
        "target_accuracy": config["target_accuracy"],
        "time_to_target": first_hit(record, config["target_metric"], config["target_accuracy"]),
        "arrival_staleness_median": float(np.median(on_arrival)),
        "arrival_staleness_p95": float(np.percentile(on_arrival, 95)),
        "application_staleness_median": float(np.median(on_apply)) if on_apply else None,
        "application_staleness_p95": float(np.percentile(on_apply, 95)) if on_apply else None,
        "native_algorithm_parameters": runner.algo_para,
        "native_algorithm_sha256": hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
        "task_data_sha256": hashlib.sha256((task / "data.json").read_bytes()).hexdigest(),
        "latency_profile_sha256": hashlib.sha256(json.dumps(profile, sort_keys=True).encode()).hexdigest(),
        "harness_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "git_commit": git.stdout.strip(), "source_contains_uncommitted_harness": True,
        "python": platform.python_version(), "torch": torch.__version__, "flgo": flgo.__version__,
        "protocol": config, "record": str(record_path.relative_to(ROOT)),
        "trace": str(trace_path.relative_to(ROOT)), "figures": figures,
        "limitations": ["One seed and one synthetic delay profile", "Different native local objectives and aggregation rules", "Evaluation occurs at first model update after each work checkpoint", "Virtual time is not calibrated seconds", "Pending FedBuff updates are not force-flushed"],
    }
    save_json(run_dir / "summary.json", summary)
    print(json.dumps({k: summary[k] for k in ("algorithm", "client_jobs_trained", "updates_applied", "updates_unapplied_in_buffer", "final_test_accuracy", "virtual_time", "wall_seconds", "time_to_target")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
