"""Process memory/CPU and sampled whole-device GPU power for local experiments."""

import ctypes
import os
import subprocess
import threading
import time


def memory_bytes():
    if os.name == "nt":
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize",
                "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage", "PrivateUsage")]
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return counters.WorkingSetSize, counters.PeakWorkingSetSize
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    return None, peak


class ResourceMonitor:
    def __init__(self):
        self.samples = []
        self.errors = []
        self.done = threading.Event()

    def sample(self):
        try:
            result = subprocess.run(["nvidia-smi", "--query-gpu=index,power.draw,memory.used,utilization.gpu",
                "--format=csv,noheader,nounits", "--id=0"], capture_output=True, text=True, timeout=4,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            if result.returncode: raise RuntimeError(result.stderr.strip())
            fields = result.stdout.strip().split(",")
            self.samples.append({"seconds": time.perf_counter()-self.started,
                "power_watts": float(fields[1]), "device_memory_mib": float(fields[2]),
                "gpu_utilization_percent": float(fields[3])})
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            if not self.errors: self.errors.append(str(error))

    def start(self):
        self.started = time.perf_counter()
        self.cpu_started = time.process_time()
        self.initial_rss, _ = memory_bytes()
        def loop():
            while not self.done.is_set():
                self.sample()
                self.done.wait(1)
        self.thread = threading.Thread(target=loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.done.set()
        self.thread.join(timeout=5)
        duration = time.perf_counter()-self.started
        rss, peak = memory_bytes()
        energy = sum((b["seconds"]-a["seconds"])*(a["power_watts"]+b["power_watts"])/2
                     for a,b in zip(self.samples,self.samples[1:])) if len(self.samples)>1 else None
        return {"measurement_wall_seconds": duration, "process_cpu_seconds": time.process_time()-self.cpu_started,
            "initial_rss_bytes": self.initial_rss, "final_rss_bytes": rss,
            "process_lifetime_peak_rss_bytes": peak, "gpu_power_samples": self.samples,
            "sampled_gpu_device_energy_joules": energy, "power_sampling_errors": self.errors,
            "energy_scope": "GPU 0 whole-device gross power, trapezoidal integration between first/last samples. Excludes CPU, host energy and unobserved endpoints; includes other GPU users. NVML estimate, not a hardware energy meter.",
            "memory_scope": "OS process lifetime peak working set including initialization; CUDA peaks reset at loop start"}
