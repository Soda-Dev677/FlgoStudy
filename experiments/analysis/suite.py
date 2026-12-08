"""Audit the local evaluation suite and export evidence for Bao's criteria."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev

from experiments.suite import ALGORITHMS, SCENARIOS, SUITE
from experiments.config import ROOT
from experiments.recording import save_json
from experiments.benchmarks.mnist.comparison import first_hit

LABELS = {"baseline": "Baseline", "delay_x3": "Delay x3", "availability_50": "50% available",
          "dropout_20": "20% dropout", "combined": "Combined", "concurrency_5": "Concurrency 5",
          "concurrency_40": "Concurrency 40"}
COLORS = {"fedavg": "#203f65", "fedasync": "#c26418", "fedbuff": "#237357"}
DISPLAY = {"fedavg": "FedAvg", "fedasync": "FedAsync", "fedbuff": "FedBuff"}


def audit(summary):
    trace = json.loads((ROOT / summary["trace"]).read_text())
    record = json.loads((ROOT / summary["record"]).read_text())
    budget = summary["client_job_budget"]
    assert summary["client_jobs_trained"] == summary["updates_received"] == budget
    assert len(trace["dispatches"]) == len(trace["arrivals"]) == budget
    assert len(trace["applications"]) == summary["updates_applied"]
    assert summary["updates_applied"] + summary["updates_unapplied_in_buffer"] == budget
    assert record["received_updates"][-1] == budget
    assert record["test_accuracy"][-1] == summary["final_test_accuracy"]
    assert record["test_loss"][-1] == summary["final_test_loss"]
    assert first_hit(record, summary["protocol"]["target_metric"], summary["target_accuracy"]) == summary["time_to_target"]
    for key in ("time", "received_updates", "applied_updates", "aggregation_count", "wall_seconds"):
        assert all(a <= b for a,b in zip(record[key],record[key][1:]))
    for key in ("test_accuracy", "test_loss", "val_accuracy", "val_loss"):
        assert len(record[key]) == len(record["time"])
        assert all(math.isfinite(x) for x in record[key])
    dispatches = {r["job_id"]: r for r in trace["dispatches"]}
    assert len(dispatches) == budget
    assert {r["job_id"] for r in trace["arrivals"]} == set(dispatches)
    assert len({r["job_id"] for r in trace["applications"]}) == len(trace["applications"])
    for collection in ("arrivals", "applications"):
        for row in trace[collection]:
            original = dispatches[row["job_id"]]
            assert all(original[k] == row[k] for k in original)
            assert row["received_virtual_time"] >= row["sent_virtual_time"]
            if collection == "applications": assert row["staleness_on_apply"] >= 0
            assert row["staleness_on_arrival"] >= 0
    assert summary["peak_inflight"] <= summary["protocol"]["concurrency"]
    r = summary["resources"]
    assert r["successful_client_round_trips"] == budget
    assert r["dispatch_attempts"] == budget + len(trace["dropped_attempts"])
    assert r["logical_upload_bytes"] == r["logical_download_bytes"] == budget*r["model_tensor_bytes"]
    assert r["process_lifetime_peak_rss_bytes"] >= r["final_rss_bytes"] > 0
    if budget == 400:
        assert summary["local_optimizer_steps"] == 3600
    else:
        assert summary["local_optimizer_steps"] > 0
    return trace


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partial", action="store_true", help="Development only: save previews outside final evidence")
    args = parser.parse_args(argv)
    folder = SUITE / "full"
    status = json.loads((folder / "status.json").read_text())
    if not args.partial and (not status.get("finished_at") or status["failed"]):
        raise RuntimeError("The full suite must finish successfully before final reporting")
    output = ROOT / ".benchmark-slide-build/partial" if args.partial else folder
    figures = output / "figures" if args.partial else ROOT / "evidence/images/bao_benchmark"
    figures.mkdir(parents=True, exist_ok=True)
    runs, repro, group_rows = [], {}, []
    sources, task_hashes = set(), set()
    summaries = {}
    for path in sorted(folder.glob("*/seed_*/*/summary.json")):
        s = json.loads(path.read_text())
        scenario = path.parents[2].name
        trace = audit(s)
        summaries[(scenario, s["seed"], s["algorithm"])] = s
        sources.add(tuple(sorted(s["source_manifest"].items())))
        task_hashes.add(s["task_data_sha256"])
        if scenario == "reproduce_baseline":
            repro[s["algorithm"]] = s
            continue
        r, hit = s["resources"], s["time_to_target"]
        import numpy as np
        arrival = [x["staleness_on_arrival"] for x in trace["arrivals"]]
        apply = [x["staleness_on_apply"] for x in trace["applications"]]
        runs.append({"scenario": scenario, "seed": s["seed"], "algorithm": s["algorithm"],
            "client_jobs": s["client_jobs_trained"], "optimizer_steps": s["local_optimizer_steps"],
            "test_accuracy": s["final_test_accuracy"], "test_loss": s["final_test_loss"],
            "virtual_time": s["virtual_time"], "wall_seconds": s["wall_seconds"],
            "target_reached": hit is not None, "target_virtual_time": hit["time"] if hit else None,
            "target_wall_seconds": hit["wall_seconds"] if hit else None,
            "arrival_staleness_median": float(np.median(arrival)), "arrival_staleness_p95": float(np.percentile(arrival,95)),
            "apply_staleness_median": float(np.median(apply)), "apply_staleness_p95": float(np.percentile(apply,95)),
            "buffer_remaining": s["updates_unapplied_in_buffer"], "peak_inflight": s["peak_inflight"],
            "peak_rss_mib": r["process_lifetime_peak_rss_bytes"]/2**20,
            "peak_cuda_allocated_mib": r["cuda_peak_allocated_bytes"]/2**20,
            "peak_cuda_reserved_mib": r["cuda_peak_reserved_bytes"]/2**20,
            "training_wall_seconds": r["training_wall_seconds"], "process_cpu_seconds": r["process_cpu_seconds"],
            "completed_jobs_per_wall_second": s["client_jobs_trained"]/s["wall_seconds"],
            "logical_communication_mib": (r["logical_upload_bytes"]+r["logical_download_bytes"])/2**20,
            "dispatch_attempts": r["dispatch_attempts"], "dropped_attempts": r["dropped_attempts"],
            "sampled_gpu_device_energy_joules": r["sampled_gpu_device_energy_joules"],
            "summary": str(path.relative_to(ROOT))})
        profile = {row["client_index"]:row["latency_virtual_units"] for row in trace["client_latency_profile"]}
        counts = Counter(row["client_index"] for row in trace["dispatches"])
        performances = {g["latency_virtual_units"]:g for g in s["group_validation_performance"]}
        for latency in sorted(set(profile.values())):
            clients = [cid for cid,l in profile.items() if l == latency]
            n = sum(counts[cid] for cid in clients)
            group_rows.append({"scenario":scenario,"seed":s["seed"],"algorithm":s["algorithm"],
                "base_latency_group":latency//s["protocol"]["latency_scale"],"latency_virtual_units":latency,
                "client_count":len(clients),"dispatch_count":n,
                "clients_never_dispatched":sum(counts[cid]==0 for cid in clients),
                "representation_ratio":(n/s["client_job_budget"])/(len(clients)/len(profile)),
                "validation_accuracy":performances[latency]["accuracy"],
                "validation_samples":performances[latency]["validation_samples"]})
    assert len(sources) <= 1, "Source changed during suite"
    assert len(task_hashes) <= 1, "Task changed during suite"
    for scenario in SCENARIOS:
        for seed in range(4):
            matched = [summaries[(scenario,seed,a)] for a in ALGORITHMS if (scenario,seed,a) in summaries]
            if matched:
                assert len({s["latency_profile_sha256"] for s in matched}) == 1
                assert len({s["initial_model_sha256"] for s in matched}) == 1
    if not args.partial:
        assert len(runs) == 84 and len(repro) == 3
    if not runs:
        raise RuntimeError("No completed evaluation runs yet")
    reproduction = []
    for algorithm, second in repro.items():
        first = summaries[("baseline",0,algorithm)]
        records = [json.loads((ROOT/s["record"]).read_text()) for s in (first,second)]
        keys = ("test_accuracy","test_loss","val_accuracy","val_loss","time","received_updates","applied_updates","aggregation_count")
        exact_curves = all(records[0][k] == records[1][k] for k in keys)
        exact_trace = json.loads((ROOT/first["trace"]).read_text()) == json.loads((ROOT/second["trace"]).read_text())
        reproduction.append({"algorithm":algorithm,"exact_final_model":first["final_model_sha256"]==second["final_model_sha256"],
                             "exact_metric_curves":exact_curves,"exact_virtual_trace":exact_trace,
                             "scope":"Same machine and environment; wall time and sampled power are not expected to match"})
    grouped = defaultdict(list)
    for row in runs: grouped[(row["scenario"],row["algorithm"])].append(row)
    aggregates = []
    numeric = [k for k in runs[0] if k not in ("scenario","algorithm","seed","summary","target_reached")]
    for (scenario,algorithm), members in sorted(grouped.items()):
        row={"scenario":scenario,"algorithm":algorithm,"seed_count":len(members),
             "target_reached_seed_count":sum(m["target_reached"] for m in members)}
        for key in numeric:
            values=[m[key] for m in members if m[key] is not None]
            row[key+"_mean"] = mean(values) if values else None
            row[key+"_std"] = stdev(values) if len(values)>1 else 0.0 if values else None
        aggregates.append(row)
    for filename, rows in (("runs.csv",runs),("aggregates.csv",aggregates),("participation_groups.csv",group_rows)):
        with (output/filename).open("w",newline="",encoding="utf-8-sig") as out:
            writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({"font.family":"Arial","font.size":14,"axes.titlesize":16,"axes.labelsize":14,"legend.fontsize":13})
    plots=[]
    def save(fig, stem):
        if args.partial:
            fig.suptitle("PREVIEW: suite incomplete, seed counts may differ",fontsize=12,color="#8A4B10")
        fig.tight_layout(pad=1.5)
        path=figures/(stem+".png");fig.savefig(path,dpi=170,facecolor="white");plt.close(fig)
        plots.append(str(path.relative_to(ROOT)))
    def bars(ax, scenarios, metric, ylabel, title, multiplier=1):
        xs=np.arange(len(scenarios));width=.24
        for ai,algorithm in enumerate(ALGORITHMS):
            data={(s,a):row for (s,a),row in [((r["scenario"],r["algorithm"]),r) for r in aggregates]}
            values=[data.get((s,algorithm),{}).get(metric+"_mean") for s in scenarios]
            errors=[data.get((s,algorithm),{}).get(metric+"_std",0) for s in scenarios]
            ys=[v*multiplier if v is not None else np.nan for v in values]
            yerr=[e*multiplier if e is not None else 0 for e in errors]
            if metric == "test_accuracy":
                ax.errorbar(xs+(ai-1)*width,ys,yerr=yerr,fmt='o',markersize=7,capsize=4,
                            label=DISPLAY[algorithm],color=COLORS[algorithm])
            else:
                ax.bar(xs+(ai-1)*width,ys,width,yerr=yerr,capsize=3,
                       label=DISPLAY[algorithm],color=COLORS[algorithm])
        ax.set(xticks=xs,xticklabels=[LABELS[s] for s in scenarios],ylabel=ylabel,title=title)
        ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
    sensitivity=list(SCENARIOS)[:5]
    fig,axes=plt.subplots(1,3,figsize=(14,4.8))
    bars(axes[0],["baseline"],"test_accuracy","Test accuracy (%)","Final quality across completed seeds" if args.partial else "Final quality across 4 seeds",100)
    bars(axes[1],["baseline"],"target_virtual_time","Virtual units","First recorded 90% accuracy")
    bars(axes[2],["baseline"],"target_wall_seconds","Seconds","Execution time to recorded 90%")
    axes[0].set_ylim(top=100);axes[0].legend(loc="upper left");save(fig,"k1_k4_baseline")
    fig,axes=plt.subplots(1,2,figsize=(14,5))
    bars(axes[0],sensitivity,"test_accuracy","Test accuracy (%)","Final quality",100)
    bars(axes[1],sensitivity,"virtual_time","Virtual units","Time to complete 400 training jobs")
    axes[0].set_ylim(top=100)
    for ax in axes: ax.tick_params(axis="x",rotation=18)
    axes[0].legend(loc="lower left");save(fig,"k3_sensitivity")
    fig,axes=plt.subplots(1,2,figsize=(14,5))
    bars(axes[0],sensitivity,"arrival_staleness_p95","Version gap","p95 staleness on arrival")
    bars(axes[1],sensitivity,"apply_staleness_p95","Version gap","p95 staleness at application")
    for ax in axes: ax.tick_params(axis="x",rotation=18)
    axes[0].legend();save(fig,"k2_staleness")
    scale=["concurrency_5","baseline","concurrency_40"]
    fig,axes=plt.subplots(1,3,figsize=(14,4.8))
    for ax,key,label,title in zip(axes,("wall_seconds","peak_rss_mib","peak_cuda_allocated_mib"),
        ("Seconds","MiB","MiB"),("Execution time","Process lifetime peak RAM","Peak allocated CUDA memory")):
        bars(ax,scale,key,label,title);ax.set_xticklabels(["5","20","40"]);ax.set_xlabel("Maximum concurrent jobs")
    axes[0].legend();save(fig,"k5_resources")
    fig,axes=plt.subplots(1,3,figsize=(14,4.8))
    for ax,key,label,title in zip(axes,("training_wall_seconds","logical_communication_mib","sampled_gpu_device_energy_joules"),
        ("Seconds","MiB","Joules"),("Local training wall time","Estimated tensor payload","Sampled whole-GPU energy")):
        bars(ax,["baseline","combined"],key,label,title)
    axes[0].legend();save(fig,"k6_cost")
    fig,axes=plt.subplots(1,2,figsize=(13.6,4.6))
    for algorithm in ALGORITHMS:
        for ax,key,multiplier in ((axes[0],"representation_ratio",1),(axes[1],"validation_accuracy",100)):
            vals=[];errs=[]
            for latency in range(1,6):
                values=[r[key]*multiplier for r in group_rows if r["scenario"]=="baseline" and r["algorithm"]==algorithm and r["base_latency_group"]==latency]
                vals.append(mean(values) if values else np.nan);errs.append(stdev(values) if len(values)>1 else 0)
            ax.errorbar(range(1,6),vals,yerr=errs,marker="o",capsize=3,label=DISPLAY[algorithm],color=COLORS[algorithm])
    axes[0].axhline(1,color="gray",linestyle="--");axes[0].set(ylabel="Dispatch share / client population share",title="Participation by latency group")
    axes[1].set(ylabel="Group validation accuracy (%)",title="Final global model on each group's data",ylim=(0,100))
    for ax in axes: ax.set(xlabel="Client latency group (virtual units)",xticks=range(1,6));ax.grid(alpha=.2)
    axes[0].legend();save(fig,"k8_fairness_quality")
    criteria=[
        {"id":"K1","status":"Measured in tested grid","evidence":"Time-to-90% with hit counts, final accuracy/loss, virtual and execution time"},
        {"id":"K2","status":"Measured in tested grid","evidence":"Arrival and application version-gap median/p95, complete event traces"},
        {"id":"K3","status":"Measured in tested grid","evidence":"Latency x1/x3, availability 1/.5, pre-training dropout 0/.2 and combined condition"},
        {"id":"K4","status":"Measured in tested grid","evidence":"Three native aggregation rules under equal completed training jobs, same split and seeds"},
        {"id":"K5","status":"Measured concurrency scaling only","evidence":"Concurrency 5/20/40, fixed 100 clients, one GPU, time/throughput/RAM/CUDA peaks; no client-count scaling"},
        {"id":"K6","status":"Measured with stated scopes","evidence":"Logical tensor payload estimate, attempts/trips, training/CPU wall time, sampled whole-GPU energy; no real network or host energy"},
        {"id":"K7","status":"Not assessed","evidence":"No physical deployment or empirical trace for the same workload, no fidelity score assigned"},
        {"id":"K8","status":"Measured in tested grid","evidence":"Successful dispatch representation and sample-weighted group validation accuracy"},
        {"id":"K9","status":"Functional evidence, no numerical score","evidence":"Clock, client-state/latency variables, subclass sampling, native aggregation modules, custom logger all exercised; suite source is runnable example"},
        {"id":"K10","status":"Artifact audit and same-environment repeat","evidence":"Saved split/config/seeds/source manifests/logs/traces, exact model and curve checks; independent reproduction remains open"},
    ]
    report={"run_count":len(runs),"repeatability_run_count":len(repro),"seed_count":4,
        "scenarios":SCENARIOS,"results":runs,"aggregates":aggregates,"reproduction":reproduction,
        "criteria":criteria,"figures":plots,"source_manifest":dict(next(iter(sources))) if sources else {},
        "limits":["Finite local MNIST IID evaluation, not a universal simulator ranking", "Equal completed jobs requires retrying dropped attempts; attempts differ",
            "FLGo dropout occurs before training, not mid-computation", "Native async dropout reservations require harness slot-release adapter",
            "Version gaps are algorithm-specific, not seconds", "Mean target times use reached seeds only; consult target_reached_seed_count",
            "Bars show mean and sample SD across four seeds", "GPU power is whole-device sampled telemetry, not isolated training or whole-system energy",
            "Synthetic clock has no empirical calibration; K7 remains unassessed", "Byzantine and LargeST excluded by current scope"]}
    save_json(output/"report.json",report)
    print(json.dumps({"runs":len(runs),"reproduction":reproduction,"figures":plots},indent=2))


if __name__ == "__main__":
    main()
