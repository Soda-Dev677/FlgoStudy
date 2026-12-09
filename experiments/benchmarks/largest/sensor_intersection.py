"""Report common LargeST sensors without loading traffic matrices or FLGo."""

import argparse
from datetime import datetime
from pathlib import Path
import re
import sys

import numpy as np

from experiments.config import ROOT, load_config
from experiments.recording import save_json


def read_sensors(directory):
    path = directory / "sensor_ids.npy"
    sensors = np.load(path, allow_pickle=False)
    if sensors.ndim != 1 or sensors.dtype.kind not in ("U", "S"):
        raise ValueError(f"{path}: expected a one-dimensional string array.")
    if sensors.dtype.kind == "S":
        sensors = np.char.decode(sensors, "utf-8", errors="strict")
    ids = sensors.tolist()
    if not ids or any(not sensor.strip() for sensor in ids):
        raise ValueError(f"{path}: sensor IDs must be nonempty strings.")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: duplicate sensor IDs.")
    return ids


def common_sensors(by_year, years):
    """Retain the earliest year's order, so later code can align columns by ID."""
    years = sorted(years)
    common = set(by_year[years[0]])
    for year in years[1:]:
        common.intersection_update(by_year[year])
    return [sensor for sensor in by_year[years[0]] if sensor in common]


def build_report(directories, years=None):
    directories = [Path(directory).resolve() for directory in directories]
    if not directories or len(set(directories)) != len(directories):
        raise ValueError("Provide at least one directory, without duplicate paths.")
    if years is None:
        years = []
        for directory in directories:
            match = re.fullmatch(r"(\d{4})(?:_full)?", directory.name)
            if not match:
                raise ValueError(
                    f"Cannot infer year from {directory.name!r}; supply --years."
                )
            years.append(int(match.group(1)))
    if len(years) != len(directories) or len(set(years)) != len(years):
        raise ValueError("Provide exactly one unique year per directory.")
    if any(type(year) is not int or not 1000 <= year <= 9999 for year in years):
        raise ValueError("Years must be four-digit integers.")

    inputs = sorted(zip(years, directories))
    by_year = {year: read_sensors(directory) for year, directory in inputs}
    all_years = sorted(by_year)
    groups = [("all", all_years)]
    for label, selected in (("1719", list(range(2017, 2020))),
                            ("1721", list(range(2017, 2022)))):
        if all(year in by_year for year in selected):
            groups.append((label, selected))

    arrays = {}
    intersections = {}
    for label, selected in groups:
        sensors = common_sensors(by_year, selected)
        filename = f"sensor_common_{label}.npy"
        arrays[filename] = np.asarray(sensors, dtype=np.str_)
        intersections[label] = {
            "years": selected, "n_sensors": len(sensors), "sensor_file": filename,
        }
    count = intersections.get("1721", {}).get("n_sensors")
    decision = (
        "pending_data" if count is None else
        "proceed" if count >= 7000 else
        "review_with_leader" if count >= 5000 else "stop_y5"
    )
    report = {
        "collected_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sensor_order": "earliest year input order; exact IDs, no trimming or sorting",
        "inputs": [
            {"year": year, "directory": str(directory),
             "n_sensors": len(by_year[year])}
            for year, directory in inputs
        ],
        "intersections": intersections,
        "y5_decision": decision,
        "y5_thresholds": {"proceed_min": 7000, "review_min": 5000},
    }
    return report, arrays


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dirs", nargs="+", type=Path, help="Cleaned yearly directories.")
    source.add_argument("--config", type=Path, help="JSON with a sensor_intersection section.")
    parser.add_argument("--years", nargs="+", type=int, help="Years in the same order as --dirs.")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--overwrite", action="store_true", help="Replace existing output files.")
    args = parser.parse_args(argv)
    if args.config and args.years:
        parser.error("With --config, set years inside sensor_intersection instead of --years.")
    try:
        if args.config:
            _, config = load_config(args.config)
            settings = config.get("sensor_intersection")
            if not isinstance(settings, dict):
                raise ValueError("Config must contain a sensor_intersection object.")
            directories = settings.get("dirs")
            if (not isinstance(directories, list) or not directories or
                    any(not isinstance(item, str) or not item for item in directories)):
                raise ValueError("sensor_intersection.dirs must be a nonempty list of paths.")
            years = settings.get("years")
            if years is not None and not isinstance(years, list):
                raise ValueError("sensor_intersection.years must be a list of integers.")
            output = args.output_dir or Path(settings.get("output_dir", "tasks/largest/sensors"))
        else:
            directories, years = args.dirs, args.years
            output = args.output_dir or Path("tasks/largest/sensors")
        directories = [(ROOT / directory).resolve() for directory in directories]
        output = (ROOT / output).resolve()
        report, arrays = build_report(directories, years)
        outputs = [output / name for name in (*arrays, "intersection_report.json")]
        if not args.overwrite:
            existing = [str(path) for path in outputs if path.exists()]
            if existing:
                raise ValueError("Output already exists; choose another --output-dir or use "
                                 f"--overwrite: {', '.join(existing)}")
        output.mkdir(parents=True, exist_ok=True)
        for filename, sensors in arrays.items():
            np.save(output / filename, sensors, allow_pickle=False)
        save_json(output / "intersection_report.json", report)
    except (OSError, ValueError, TypeError, KeyError, EOFError) as error:
        print(f"Sensor intersection failed: {error}", file=sys.stderr)
        return 1

    print("Years                         Sensors")
    for item in report["inputs"]:
        print(f"{str(item['year']):<29} {item['n_sensors']}")
    for item in report["intersections"].values():
        label = " & ".join(map(str, item["years"]))
        print(f"{label:<29} {item['n_sensors']}")
    print(f"Y5 decision: {report['y5_decision']}")
    print(f"Saved: {output / 'intersection_report.json'}")
    return 0
