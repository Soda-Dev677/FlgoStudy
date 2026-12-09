"""Collect machine information with python -m experiments collect-env."""

import argparse
from datetime import datetime
import importlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


def machine_info():
    """Use Windows CIM without extra packages; use psutil on other platforms."""
    if os.name == "nt":
        command = """
$ErrorActionPreference = 'Stop'
$processors = @(Get-CimInstance Win32_Processor)
$system = Get-CimInstance Win32_ComputerSystem
[ordered]@{
    cpu = (($processors | ForEach-Object { $_.Name.Trim() }) -join '; ')
    cores_physical = [int](($processors | Measure-Object NumberOfCores -Sum).Sum)
    cores_logical = [int](($processors | Measure-Object NumberOfLogicalProcessors -Sum).Sum)
    ram_bytes = [long]$system.TotalPhysicalMemory
} | ConvertTo-Json -Compress
"""
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            raise RuntimeError(f"Windows hardware query failed: {result.stderr.strip()}")
        info = json.loads(result.stdout)
    else:
        try:
            import psutil
        except ImportError as error:
            raise RuntimeError(
                "On this OS, install psutil using this Python: python -m pip install psutil"
            ) from error
        info = {
            "cpu": platform.processor(),
            "cores_physical": psutil.cpu_count(logical=False),
            "cores_logical": psutil.cpu_count(logical=True),
            "ram_bytes": psutil.virtual_memory().total,
        }
    if not info.get("cpu"):
        raise RuntimeError("Could not determine CPU name.")
    for key in ("cores_physical", "cores_logical", "ram_bytes"):
        if not isinstance(info.get(key), int) or info[key] <= 0:
            raise RuntimeError(f"Could not determine {key}.")
    return info


def collect_environment():
    hardware = machine_info()
    modules = {}
    for name in ("numpy", "torch", "flgo"):
        try:
            modules[name] = importlib.import_module(name)
        except Exception as error:
            raise RuntimeError(
                f"Cannot import {name} with {sys.executable}: {error}"
            ) from error
    versions = {}
    for name, module in modules.items():
        version = getattr(module, "__version__", None)
        if not version and name != "flgo":
            raise RuntimeError(f"Cannot determine {name} version.")
        versions[name] = str(version) if version else "unknown"
    return {
        "cpu": hardware["cpu"],
        "cores_physical": hardware["cores_physical"],
        "cores_logical": hardware["cores_logical"],
        "ram_gb": round(hardware["ram_bytes"] / 1_000_000_000, 2),
        "os": platform.platform(),
        "python": platform.python_version(),
        **versions,
        "cuda_available": bool(modules["torch"].cuda.is_available()),
        "collected_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python_executable": sys.executable,
        "flgo_path": str(Path(modules["flgo"].__file__).resolve()),
        "ram_unit": "GB (10^9 bytes), total installed physical memory",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=Path("evidence/environments/env.json"),
        help="JSON destination (default: evidence/environments/env.json, relative to cwd).",
    )
    args = parser.parse_args(argv)
    try:
        environment = collect_environment()
        payload = json.dumps(environment, ensure_ascii=False, indent=2) + "\n"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    except Exception as error:
        print(f"Environment collection failed: {error}", file=sys.stderr)
        return 1
    print(payload, end="")
    print(f"Saved: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
