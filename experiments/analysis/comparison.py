"""Validate the three full runs and export a comparison table and figures."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, stdev

from experiments.config import ROOT
from experiments.recording import save_json


def participation_by_latency(trace):
    profile = {}
    for row in trace["client_latency_profile"]:
        client_index = int(row["client_index"])
        if client_index in profile:
            raise ValueError(f"Duplicate client in latency profile: {client_index}")
        profile[client_index] = int(row["latency_virtual_units"])
    if not profile:
        raise ValueError("Latency profile is empty")

    dispatch_counts = Counter({client_index: 0 for client_index in profile})
    for dispatch in trace["dispatches"]:
        client_index = int(dispatch["client_index"])
        if client_index not in profile:
            raise ValueError(f"Dispatch references unknown client: {client_index}")
        if int(dispatch["latency"]) != profile[client_index]:
            raise ValueError(f"Dispatch latency differs from profile for client {client_index}")
        dispatch_counts[client_index] += 1

    total_dispatches = len(trace["dispatches"])
    if total_dispatches == 0:
        raise ValueError("Trace contains no dispatches")

    rows = []
    for latency in sorted(set(profile.values())):
        clients = [client_index for client_index, value in profile.items() if value == latency]
        client_count = len(clients)
        dispatch_count = sum(dispatch_counts[client_index] for client_index in clients)
        client_share = client_count / len(profile)
        dispatch_share = dispatch_count / total_dispatches
        rows.append({
            "latency_virtual_units": latency,
            "client_count": client_count,
            "dispatch_count": dispatch_count,
            "clients_never_dispatched": sum(dispatch_counts[client_index] == 0 for client_index in clients),
            "mean_dispatches_per_client": round(dispatch_count / client_count, 4),
            "client_population_share_percent": round(client_share * 100, 2),
            "dispatch_share_percent": round(dispatch_share * 100, 2),
            "representation_ratio": round(dispatch_share / client_share, 4),
        })
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repeat-seeds", type=int, nargs="+", default=[],
        help="Include completed repeat runs stored under comparison/repeats",
    )
    args = parser.parse_args(argv)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    task = ROOT / "tasks/mnist_iid_100clients_readme"
    folder = task / "comparison"
    algorithms = ("fedavg", "fedasync", "fedbuff")
    summaries = {name: json.loads((folder / name / "summary.json").read_text()) for name in algorithms}
    records = {name: json.loads((ROOT / s["record"]).read_text()) for name, s in summaries.items()}
    for key in ("client_job_budget", "local_optimizer_steps", "task_data_sha256", "latency_profile_sha256", "harness_sha256"):
        if len({s[key] for s in summaries.values()}) != 1:
            raise ValueError(f"Runs have mismatched {key}")
    if any(s["client_jobs_trained"] != 400 or s["updates_received"] != 400 for s in summaries.values()):
        raise ValueError("All three final runs must finish the 400-job protocol")
    participation_rows = []
    for name, s in summaries.items():
        trace = json.loads((ROOT / s["trace"]).read_text())
        if len(trace["dispatches"]) != 400 or len(trace["arrivals"]) != 400:
            raise ValueError(f"Incomplete trace for {name}")
        if len(trace["applications"]) != s["updates_applied"]:
            raise ValueError(f"Applied-update count mismatch for {name}")
        if s["updates_applied"] + s["updates_unapplied_in_buffer"] != 400:
            raise ValueError(f"Buffer accounting mismatch for {name}")
        if any(row["staleness_on_apply"] < 0 for row in trace["applications"]):
            raise ValueError(f"Negative staleness for {name}")
        if s["peak_inflight"] > 20:
            raise ValueError(f"Concurrency exceeds protocol for {name}")
        seed = int(s.get("seed", s["protocol"]["options"]["seed"]))
        participation_rows.extend(
            {"seed": seed, "algorithm": name, **row}
            for row in participation_by_latency(trace)
        )
    if len(set(args.repeat_seeds)) != len(args.repeat_seeds):
        raise ValueError("Repeat seeds must be unique")
    baseline_seeds = {int(s.get("seed", s["protocol"]["options"]["seed"])) for s in summaries.values()}
    if baseline_seeds.intersection(args.repeat_seeds):
        raise ValueError("Repeat seeds must not duplicate the baseline seed")

    repeat_harness_hashes = set()
    for seed in args.repeat_seeds:
        for name in algorithms:
            run_dir = folder / "repeats" / f"seed_{seed}" / name
            summary_path = run_dir / "summary.json"
            if not summary_path.is_file():
                raise FileNotFoundError(f"Missing repeat summary: {summary_path}")
            repeat = json.loads(summary_path.read_text())
            baseline = summaries[name]
            if repeat["algorithm"] != name or int(repeat["seed"]) != seed:
                raise ValueError(f"Repeat summary identity mismatch: {summary_path}")
            for key in ("client_job_budget", "local_optimizer_steps", "task_data_sha256",
                        "latency_profile_sha256", "native_algorithm_sha256"):
                if repeat[key] != baseline[key]:
                    raise ValueError(f"Repeat {seed} has mismatched {key} for {name}")
            baseline_options = baseline["protocol"]["options"]
            repeat_options = repeat["protocol"]["options"]
            if {k: v for k, v in repeat_options.items() if k != "seed"} != {
                k: v for k, v in baseline_options.items() if k != "seed"
            }:
                raise ValueError(f"Repeat {seed} has mismatched options for {name}")
            if repeat["client_jobs_trained"] != 400 or repeat["updates_received"] != 400:
                raise ValueError(f"Repeat {seed} did not finish the 400-job protocol for {name}")
            trace = json.loads((ROOT / repeat["trace"]).read_text())
            if len(trace["dispatches"]) != 400 or len(trace["arrivals"]) != 400:
                raise ValueError(f"Incomplete repeat trace for {name}, seed {seed}")
            if len(trace["applications"]) != repeat["updates_applied"]:
                raise ValueError(f"Applied-update count mismatch for {name}, seed {seed}")
            if repeat["updates_applied"] + repeat["updates_unapplied_in_buffer"] != 400:
                raise ValueError(f"Buffer accounting mismatch for {name}, seed {seed}")
            participation_rows.extend(
                {"seed": seed, "algorithm": name, **row}
                for row in participation_by_latency(trace)
            )
            repeat_harness_hashes.add(repeat["harness_sha256"])
    if len(repeat_harness_hashes) > 1:
        raise ValueError("Repeat runs used different harness versions")

    run_totals = {}
    for row in participation_rows:
        key = (row["seed"], row["algorithm"])
        totals = run_totals.setdefault(key, {"clients": 0, "dispatches": 0})
        totals["clients"] += row["client_count"]
        totals["dispatches"] += row["dispatch_count"]
    grouped_ratios = {}
    for row in participation_rows:
        key = (row["algorithm"], row["latency_virtual_units"])
        totals = run_totals[(row["seed"], row["algorithm"])]
        ratio = (row["dispatch_count"] / totals["dispatches"]) / (
            row["client_count"] / totals["clients"]
        )
        grouped_ratios.setdefault(key, []).append(ratio)
    participation_aggregates = []
    for (algorithm, latency), ratios in sorted(grouped_ratios.items()):
        mean_ratio = mean(ratios)
        participation_aggregates.append({
            "algorithm": algorithm,
            "latency_virtual_units": latency,
            "seed_count": len(ratios),
            "mean_representation_ratio": round(mean_ratio, 4),
            "std_representation_ratio": round(stdev(ratios), 4) if len(ratios) > 1 else 0.0,
            "min_representation_ratio": min(ratios),
            "max_representation_ratio": max(ratios),
        })
    rows = []
    for name, s in summaries.items():
        hit = s["time_to_target"]
        rows.append({"algorithm": name, "client_jobs": s["client_jobs_trained"],
                     "optimizer_steps": s["local_optimizer_steps"],
                     "applied_updates": s["updates_applied"],
                     "buffer_remaining": s["updates_unapplied_in_buffer"],
                     "aggregations": s["aggregation_count"],
                     "test_accuracy": s["final_test_accuracy"], "test_loss": s["final_test_loss"],
                     "virtual_time": s["virtual_time"], "wall_seconds": s["wall_seconds"],
                     "target_90_reached": hit is not None,
                     "target_virtual_time": hit["time"] if hit else None,
                     "target_wall_seconds": hit["wall_seconds"] if hit else None,
                     "target_received_updates": hit["received_updates"] if hit else None,
                     "staleness_median_at_apply": s["application_staleness_median"],
                     "staleness_p95_at_apply": s["application_staleness_p95"]})
    with (folder / "comparison.csv").open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    participation_path = folder / "participation_fairness.csv"
    with participation_path.open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.DictWriter(output, fieldnames=list(participation_rows[0]))
        writer.writeheader()
        writer.writerows(participation_rows)
    image_dir = ROOT / "evidence/images/mnist_async_comparison"
    image_dir.mkdir(parents=True, exist_ok=True)
    colors = {"fedavg": "#203f65", "fedasync": "#c26418", "fedbuff": "#237357"}
    figures = []
    for x_key, x_label, y_key, y_label, stem in (
        ("time", "Simulated time (virtual units)", "test_accuracy", "Test accuracy", "comparison_accuracy_virtual_time"),
        ("received_updates", "Completed client training jobs", "test_accuracy", "Test accuracy", "comparison_accuracy_work"),
        ("wall_seconds", "Actual simulator execution time (seconds)", "test_accuracy", "Test accuracy", "comparison_accuracy_wall_time"),
        ("received_updates", "Completed client training jobs", "test_loss", "Test loss", "comparison_loss_work"),
    ):
        fig, ax = plt.subplots(figsize=(10, 5.5))
        for name, record in records.items():
            ax.plot(record[x_key], record[y_key], marker="o", markersize=4,
                    color=colors[name], label=name, linewidth=2)
        if y_key.endswith("accuracy"):
            ax.axhline(.9, color="#7a7a7a", linestyle="--", label="90% target")
            ax.set_ylim(0, 1)
        ax.set(xlabel=x_label, ylabel=y_label,
               title="MNIST IID / 100 clients / 400 completed jobs / shared latency profile")
        ax.grid(alpha=.25)
        ax.legend()
        fig.tight_layout()
        path = image_dir / f"{stem}.png"
        fig.savefig(path, dpi=200)
        plt.close(fig)
        figures.append(str(path.relative_to(ROOT)))
    fig, ax = plt.subplots(figsize=(9, 5))
    medians = [s["application_staleness_median"] for s in summaries.values()]
    p95 = [s["application_staleness_p95"] for s in summaries.values()]
    xs = list(range(3))
    ax.bar([x-.17 for x in xs], medians, .34, color="#203f65", label="Median")
    ax.bar([x+.17 for x in xs], p95, .34, color="#c26418", label="p95")
    ax.set(xticks=xs, xticklabels=list(summaries), ylabel="Model-version gap at application",
           title="Applied-update staleness / one seed / shared latency profile")
    ax.legend()
    ax.grid(axis="y", alpha=.2)
    fig.tight_layout()
    path = image_dir / "comparison_staleness.png"
    fig.savefig(path, dpi=200)
    plt.close(fig)
    figures.append(str(path.relative_to(ROOT)))
    save_json(folder / "comparison.json", {
        "protocol": summaries["fedavg"]["protocol"], "results": rows, "figures": figures,
        "participation_fairness": {
            "grouping": "Exact client latency in virtual units",
            "representation_ratio_definition": "Group dispatch share divided by group client-population share; below 1 means underrepresented relative to population size.",
            "aggregate_precision": "Aggregates are calculated from raw client and dispatch counts before display rounding.",
            "variation_metric": "Sample standard deviation across seeds (n-1)",
            "results": participation_rows,
            "aggregate_by_latency": participation_aggregates,
            "limitations": ["One fixed synthetic latency profile across seeds", "Dispatch frequency does not measure data contribution or model impact"],
        },
        "interpretation_limits": ["One seed and one artificial latency profile", "Native defaults, no hyperparameter tuning", "FedAsync uses a proximal local objective; FedBuff uses its native buffered delta update", "No causal claim from virtual time to real deployment performance", "Not a full K1-K10 assessment"]})
    print(json.dumps(rows, indent=2))
    print(f"Table: {folder / 'comparison.csv'}")
    print(f"Participation fairness: {participation_path}")
    print(f"Figures: {image_dir}")


if __name__ == "__main__":
    main()
