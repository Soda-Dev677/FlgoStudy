"""Run FedAvg and export learning curves using FLGo's built-in analyzer.

From an activated virtual environment, run:
    python -u run_baseline.py
"""

import argparse
import json
import subprocess
import time
import warnings
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = PROJECT_DIR / "configs" / "fedavg_mnist.json"


def export_results(task_path, record_path, config_path, config, elapsed=None):
    # Save figures without opening blocking GUI windows (also works on a server).
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import flgo.experiment.analyzer as analyzer

    record = analyzer.JsonRecord(str(task_path), record_path.name)
    record.set_legend([])
    rounds = record.data["communication_round"]
    figure_dir = PROJECT_DIR / "evidence" / "images" / config_path.stem
    figure_dir.mkdir(parents=True, exist_ok=True)
    painter = analyzer.Painter([record], legend=False)
    figures = []
    metrics = (
        ("test_accuracy", "Test accuracy"),
        ("test_loss", "Test loss"),
        ("val_accuracy", "Validation accuracy"),
        ("val_loss", "Validation loss"),
    )
    for metric, label in metrics:
        values = record.data.get(metric)
        if values is None:
            continue
        if len(values) != len(rounds):
            raise ValueError(f"Incomplete record: {metric} has {len(values)} values for {len(rounds)} evaluations")
        with plt.rc_context({"figure.figsize": (9, 5), "font.size": 12}):
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="FigureCanvasAgg is non-interactive.*")
                painter.create_figure(analyzer.Curve, {
                    "args": {"x": "communication_round", "y": metric},
                    "obj_option": {"color": "#203f65", "marker": "o", "linewidth": 2},
                    "fig_option": {
                        "xlabel": "Communication round", "ylabel": label,
                        "title": f"FedAvg on MNIST IID - {config['num_clients']} clients",
                    },
                })
            figure = plt.gcf()
            axis = figure.axes[0]
            axis.grid(alpha=0.25)
            if metric.endswith("accuracy"):
                axis.set_ylim(0, 1)
            figure.tight_layout()
            path = figure_dir / f"{metric}.png"
            figure.savefig(path, dpi=200, bbox_inches="tight")
            plt.close(figure)
            figures.append(str(path.relative_to(PROJECT_DIR)))
            print(f"Figure: {path}", flush=True)

    def git_output(*arguments):
        result = subprocess.run(["git", *arguments], cwd=PROJECT_DIR,
                                capture_output=True, text=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    summary = {
        "config": str(config_path), "record": str(record_path),
        "git_commit": git_output("rev-parse", "HEAD"),
        "working_tree_dirty": bool(git_output("status", "--porcelain")),
        "options": record.option, "partition_seed": config["partition_seed"],
        "num_clients": config["num_clients"], "figures": figures,
        "training_wall_clock_seconds": elapsed,
        "final_round": rounds[-1],
        "final_test_accuracy": record.data["test_accuracy"][-1],
        "final_test_loss": record.data["test_loss"][-1],
    }
    summary_path = task_path / "analysis" / f"{config_path.stem}_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Final test accuracy: {summary['final_test_accuracy']:.2%}", flush=True)
    print(f"Final test loss: {summary['final_test_loss']:.4f}", flush=True)
    print(f"Summary: {summary_path}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=CONFIG_PATH,
                        help="JSON config, relative to the project directory")
    parser.add_argument("--plot-only", action="store_true",
                        help="Export plots from a matching saved record without training")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else PROJECT_DIR / args.config
    config_path = config_path.resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    task_path = PROJECT_DIR / config["task_path"]

    if args.plot_only:
        candidates = []
        for path in (task_path / "record").glob("fedavg_*.json"):
            saved = json.loads(path.read_text(encoding="utf-8"))["option"]
            if all(saved.get(key) == value for key, value in config["options"].items()):
                candidates.append(path)
        if not candidates:
            raise FileNotFoundError(f"No saved FedAvg result matching {config_path}. Run training first.")
        info = json.loads((task_path / "info").read_text(encoding="utf-8"))
        if info["num_clients"] != config["num_clients"]:
            raise ValueError("Saved task client count differs from config")
        record_path = max(candidates, key=lambda path: path.stat().st_mtime_ns)
        print(f"Plotting saved record: {record_path}", flush=True)
        export_results(task_path, record_path, config_path, config)
        return

    task_path.parent.mkdir(parents=True, exist_ok=True)

    # Importing the MNIST benchmark downloads the dataset on the first run.
    import flgo
    import flgo.algorithm.fedavg as fedavg
    import flgo.benchmark.mnist_classification as mnist
    import flgo.benchmark.partition as partition

    print(f"FLGo source: {flgo.__file__}", flush=True)
    print(f"Configuration: {config_path}", flush=True)
    print(f"Task: {task_path}", flush=True)

    if not task_path.exists():
        flgo.gen_task_by_(
            mnist,
            partition.IIDPartitioner(num_clients=config["num_clients"]),
            task_path=str(task_path),
            seed=config["partition_seed"],
        )

    if not (task_path / "info").is_file():
        raise RuntimeError(
            f"Task creation did not complete: {task_path}. "
            "Check the preceding output. Existing task data was preserved."
        )

    info = json.loads((task_path / "info").read_text(encoding="utf-8"))
    if info["num_clients"] != config["num_clients"]:
        raise ValueError("Existing task client count differs from config; use a different task_path")

    runner = flgo.init(str(task_path), fedavg, config["options"])
    start = time.perf_counter()
    runner.run()
    elapsed = time.perf_counter() - start

    print(f"Training wall-clock time: {elapsed:.2f} seconds", flush=True)
    print(f"Logs: {task_path / 'log'}", flush=True)
    print(f"Results: {task_path / 'record'}", flush=True)
    logger = runner.gv.logger
    record_path = Path(logger.get_output_path()) / logger.get_output_name()
    export_results(task_path, record_path, config_path, config, elapsed)


if __name__ == "__main__":
    main()
