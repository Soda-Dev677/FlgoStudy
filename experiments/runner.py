"""Dispatch console commands; dataset modules own their existing training loops."""

import argparse
import importlib

COMMANDS = {
    "collect-env": "experiments.collect_env",
    "sensor-intersection": "experiments.benchmarks.largest.sensor_intersection",
    "largest-setup": "experiments.benchmarks.largest.setup_flgo",
    "largest-run": "experiments.benchmarks.largest.run_experiment",
    "baseline": "experiments.benchmarks.mnist.baseline",
    "latency": "experiments.benchmarks.mnist.latency",
    "compare": "experiments.benchmarks.mnist.comparison",
    "suite": "experiments.suite",
    "summarize-comparison": "experiments.analysis.comparison",
    "summarize-suite": "experiments.analysis.suite",
}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Use COMMAND --help for command options.")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("arguments", nargs=argparse.REMAINDER, help="Options passed to the selected command")
    args = parser.parse_args(argv)
    return importlib.import_module(COMMANDS[args.command]).main(args.arguments)
