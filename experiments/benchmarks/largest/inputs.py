"""Validate LargeST data/task identity before importing a benchmark or training."""

import hashlib
import json
import math
import os
from pathlib import Path
import zipfile

from experiments.config import ROOT


PACKAGE = Path(__file__).resolve().parent
REQUIRED_FILES = ("his.npz", "idx_train.npy", "idx_val.npy", "idx_test.npy",
                  "report.json", "sensor_ids.npy", "miss_ratio.npy")
PROTOCOL = {"seq_x": 12, "seq_y": 12, "hidden": 64, "layers": 2}


def read_json(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def stream_hash(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def file_hash(path):
    with Path(path).open("rb") as stream:
        return stream_hash(stream)


def npy_header(stream):
    import numpy as np
    version = np.lib.format.read_magic(stream)
    if version == (1, 0):
        return np.lib.format.read_array_header_1_0(stream)
    if version == (2, 0):
        return np.lib.format.read_array_header_2_0(stream)
    raise ValueError(f"Unsupported NPY header version {version}.")


def set_data_environment(directory, group_size, eval_nodes):
    os.environ["LARGEST_DIR"] = str(directory)
    os.environ["LARGEST_GROUP_SIZE"] = str(group_size)
    os.environ["LARGEST_EVAL_NODES"] = str(eval_nodes)
    for name, value in PROTOCOL.items():
        os.environ[f"LARGEST_{name.upper()}"] = str(value)


def validate_data(directory, years):
    """Read small arrays/headers; never decompress the full traffic matrix to RAM."""
    import numpy as np
    from .sensor_intersection import read_sensors

    directory = (ROOT / directory).resolve()
    for name in REQUIRED_FILES:
        if not (directory / name).is_file():
            raise FileNotFoundError(f"Thieu file {directory / name}.")
    report = read_json(directory / "report.json")
    sensors = read_sensors(directory)
    with zipfile.ZipFile(directory / "his.npz") as archive:
        with archive.open("data.npy") as stream:
            shape, fortran_order, dtype = npy_header(stream)
    if len(shape) != 3 or shape[2] != 1 or dtype != np.dtype("float32") or fortran_order:
        raise ValueError("his.npz data must be C-order float32 [T, N, 1].")
    if shape[1] != len(sensors) or shape[1] == 0:
        raise ValueError("sensor_ids.npy count does not match his.npz columns.")
    with np.load(directory / "his.npz", allow_pickle=False) as archive:
        mean, std = float(archive["mean"]), float(archive["std"])
        timestamps = archive["time"]
        archive_sensors = archive["sensor"]
    if archive_sensors.dtype.kind == "S":
        archive_sensors = np.char.decode(archive_sensors, "utf-8")
    if archive_sensors.tolist() != sensors:
        raise ValueError("Sensor order in his.npz differs from sensor_ids.npy.")
    if not math.isfinite(mean) or not math.isfinite(std) or std <= 0:
        raise ValueError("Invalid scaler mean/std.")
    if (timestamps.shape != (shape[0],) or timestamps.dtype.kind not in "iu" or
            not np.all(np.diff(timestamps) == 15 * 60 * 1_000_000_000)):
        raise ValueError("Expected continuous 15-minute timestamps in int64 nanoseconds.")
    actual_years = np.unique(timestamps.astype("datetime64[ns]").astype("datetime64[Y]")
                             .astype(np.int64) + 1970).tolist()
    if actual_years != sorted(years):
        raise ValueError(f"Data years {actual_years} != requested years {years}.")
    if "years" in report and report["years"] != actual_years:
        raise ValueError("report.json years disagree with timestamps.")

    aliases = {"n_sensors_raw": "cols_raw", "n_sensors_kept": "nodes_kept",
               "n_train": "num_train", "n_val": "num_val", "n_test": "num_test"}
    metadata = {"years": actual_years, "scaler_mean": mean, "scaler_std": std}
    for key, alias in aliases.items():
        value = report.get(key, report.get(alias))
        if type(value) is not int or value <= 0:
            raise ValueError(f"report.json needs positive integer {key} (or {alias}).")
        if key in report and alias in report and report[key] != report[alias]:
            raise ValueError(f"Conflicting report fields: {key}/{alias}.")
        metadata[key] = value
    if metadata["n_sensors_kept"] != shape[1]:
        raise ValueError("Sensor count in report.json differs from data.")
    if metadata["n_sensors_raw"] < shape[1]:
        raise ValueError("Raw sensor count is smaller than kept count.")
    for key, value in (("scaler_mean", mean), ("scaler_std", std)):
        if not math.isclose(float(report[key]), value, rel_tol=1e-6, abs_tol=1e-6):
            raise ValueError(f"Scaler mismatch between report.json and his.npz: {key}.")
    indices = {}
    for split in ("train", "val", "test"):
        index = np.load(directory / f"idx_{split}.npy", allow_pickle=False)
        if (index.ndim != 1 or index.dtype != np.dtype("int64") or not len(index) or
                index[0] < 11 or index[-1] + 12 >= shape[0] or
                not np.all(np.diff(index) > 0)):
            raise ValueError(f"Invalid ordered int64 anchors: idx_{split}.npy.")
        if len(index) != metadata[f"n_{split}"]:
            raise ValueError(f"report.json count differs from idx_{split}.npy.")
        indices[split] = index
    if not (indices["train"][-1] < indices["val"][0] and
            indices["val"][-1] < indices["test"][0]):
        raise ValueError("Train/validation/test anchors are not in chronological order.")
    missing = np.load(directory / "miss_ratio.npy", allow_pickle=False)
    if (missing.shape != (metadata["n_sensors_raw"],) or
            not np.isfinite(missing).all() or (missing < 0).any() or (missing > 1).any()):
        raise ValueError("Invalid miss_ratio.npy or raw sensor count.")
    for key in ("seq_x", "seq_y"):
        if report.get(key, PROTOCOL[key]) != PROTOCOL[key]:
            raise ValueError(f"This benchmark requires {key}={PROTOCOL[key]}.")
    if "shape" in report and list(shape) != report["shape"]:
        raise ValueError("report.json shape differs from his.npz.")
    hashes = {name: file_hash(directory / name) for name in REQUIRED_FILES}
    fingerprint = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return {"directory": directory, "metadata": metadata, "indices": indices,
            "shape": shape, "timestamps": timestamps, "hashes": hashes,
            "fingerprint": fingerprint}


def validate_caches(data, eval_nodes):
    """Reject stale Khang-format caches without loading a full year into RAM."""
    import numpy as np

    directory = data["directory"]
    cache_names = ("data_f32.npy", "time_cache.npy", "cache_meta.json")
    present = [(directory / name).exists() for name in cache_names]
    if any(present) and not all(present):
        raise ValueError("Incomplete data cache; use a fresh data directory or repair its cache.")
    columns = np.unique(np.linspace(0, data["shape"][1] - 1,
                                   min(eval_nodes, data["shape"][1])).astype(np.int64))
    eval_path = directory / f"eval_matrix_{len(columns)}.npy"
    if not any(present):
        if eval_path.exists():
            raise ValueError("Evaluation cache exists without its data cache; use fresh data.")
        return
    meta = read_json(directory / "cache_meta.json")
    for key in ("mean", "std"):
        if meta.get(key) != data["metadata"][f"scaler_{key}"]:
            raise ValueError(f"Stale cache scaler: {key}.")
    if not np.array_equal(np.load(directory / "time_cache.npy", allow_pickle=False),
                          data["timestamps"]):
        raise ValueError("Stale time_cache.npy.")
    with (directory / "data_f32.npy").open("rb") as stream:
        shape, order, dtype = npy_header(stream)
        if tuple(shape) != tuple(data["shape"]) or order or dtype != np.dtype("float32"):
            raise ValueError("Invalid data_f32.npy cache header.")
        cache_digest = stream_hash(stream)
    with zipfile.ZipFile(directory / "his.npz") as archive:
        with archive.open("data.npy") as stream:
            npy_header(stream)
            source_digest = stream_hash(stream)
    if cache_digest != source_digest:
        raise ValueError("Stale data_f32.npy: contents differ from his.npz.")
    if eval_path.exists():
        cached = np.load(eval_path, mmap_mode="r", allow_pickle=False)
        raw = np.load(directory / "data_f32.npy", mmap_mode="r", allow_pickle=False)
        if cached.shape != (data["shape"][0], len(columns)):
            raise ValueError("Invalid evaluation cache shape.")
        for start in range(0, len(cached), 1024):
            if not np.array_equal(cached[start:start + 1024], raw[start:start + 1024, columns, 0]):
                raise ValueError("Stale evaluation cache: sensor selection/content differs.")


def benchmark_manifest(module):
    prefix = "experiments.benchmarks.largest.generated."
    if not isinstance(module, str) or not module.startswith(prefix):
        raise ValueError("Use a benchmark generated by largest-setup in this checkout.")
    name = module[len(prefix):]
    if not name.isidentifier():
        raise ValueError("Invalid generated benchmark module name.")
    directory = PACKAGE / "generated" / name
    files = ("__init__.py", "config.py", "core.py", "model/default_model.py")
    return {name: file_hash(directory / name) for name in files}


def validate_task(task, data, group_size, eval_nodes, require_manifest=True):
    task = (ROOT / task).resolve()
    info = read_json(task / "info")
    feddata = read_json(task / "data.json")
    names = feddata.get("client_names")
    expected = math.ceil(data["shape"][1] / group_size)
    if not isinstance(names, list) or len(names) != expected or info.get("num_clients") != expected:
        raise ValueError(f"Task co {len(names) if isinstance(names, list) else '?'} client "
                         f"nhung config tinh ra {expected} nhom. Sai cau hinh.")
    if (any(not isinstance(name, str) for name in names) or len(set(names)) != len(names)
            or info.get("partitioner") != "Deconcat"):
        raise ValueError("Expected distinct client names and Deconcat partitioning.")
    count = data["metadata"]["n_train"]
    for cid, name in enumerate(names):
        indices = feddata.get(name, {}).get("data")
        if not isinstance(indices, list) or len(indices) != count:
            raise ValueError("So mau khong khop. Task duoc sinh tu du lieu khac.")
        if any(type(value) is not int or value != cid * count + offset
               for offset, value in enumerate(indices)):
            raise ValueError(f"Client {name} has incorrect group/sample indices.")
    if require_manifest:
        manifest = read_json(task / "largest_manifest.json")
        expected_values = {"data_fingerprint": data["fingerprint"], "group_size": group_size,
                           "eval_nodes": eval_nodes, "protocol": PROTOCOL,
                           "benchmark": info["benchmark"]}
        for key, value in expected_values.items():
            if manifest.get(key) != value:
                raise ValueError(f"Task manifest mismatch: {key}. Generate a new task.")
        if manifest.get("benchmark_sources") != benchmark_manifest(info["benchmark"]):
            raise ValueError("Benchmark source changed after task generation. Generate a new task.")
    return info, expected
