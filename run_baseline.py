"""Run a small FedAvg baseline using the local FLGo source tree.

From an activated virtual environment, run:
    python -u run_baseline.py
"""

import json
import time
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent
CONFIG_PATH = PROJECT_DIR / "configs" / "fedavg_mnist.json"


def main():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    task_path = PROJECT_DIR / config["task_path"]
    task_path.parent.mkdir(parents=True, exist_ok=True)

    # Importing the MNIST benchmark downloads the dataset on the first run.
    import flgo
    import flgo.algorithm.fedavg as fedavg
    import flgo.benchmark.mnist_classification as mnist
    import flgo.benchmark.partition as partition

    print(f"FLGo source: {flgo.__file__}", flush=True)
    print(f"Configuration: {CONFIG_PATH}", flush=True)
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

    runner = flgo.init(str(task_path), fedavg, config["options"])
    start = time.perf_counter()
    runner.run()
    elapsed = time.perf_counter() - start

    print(f"Training wall-clock time: {elapsed:.2f} seconds", flush=True)
    print(f"Logs: {task_path / 'log'}", flush=True)
    print(f"Results: {task_path / 'record'}", flush=True)


if __name__ == "__main__":
    main()
