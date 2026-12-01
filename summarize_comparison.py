"""Validate the three full runs and export a comparison table and figures."""

import csv
import json
from pathlib import Path

from run_comparison import ROOT, save_json


def main():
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
        "interpretation_limits": ["One seed and one artificial latency profile", "Native defaults, no hyperparameter tuning", "FedAsync uses a proximal local objective; FedBuff uses its native buffered delta update", "No causal claim from virtual time to real deployment performance", "Not a full K1-K10 assessment"]})
    print(json.dumps(rows, indent=2))
    print(f"Table: {folder / 'comparison.csv'}")
    print(f"Figures: {image_dir}")


if __name__ == "__main__":
    main()
