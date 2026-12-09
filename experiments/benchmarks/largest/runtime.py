"""Resource and timing hooks shared by LargeST setup and training commands."""

from contextlib import contextmanager
import math
import os
import threading
import time

from experiments.monitoring import memory_bytes


class MemorySampler:
    """Sample this console process's RSS; never spawn a detached process."""

    def __init__(self, interval=2.0):
        self.interval = interval
        self.peak = None
        self.samples = 0
        self.errors = []
        self.done = threading.Event()
        self.thread = None
        self.stopped = False

    def sample(self):
        try:
            if os.name == "nt":
                rss, _ = memory_bytes()
            else:
                import psutil
                rss = psutil.Process().memory_info().rss
            self.peak = max(self.peak or 0, rss)
            self.samples += 1
        except Exception as error:
            message = f"{type(error).__name__}: {error}"
            if message not in self.errors:
                self.errors.append(message)

    def start(self):
        self.sample()

        def loop():
            while not self.done.wait(self.interval):
                self.sample()

        self.thread = threading.Thread(target=loop, name="largest-memory-sampler")
        self.thread.start()

    def stop(self):
        if self.stopped:
            return
        self.done.set()
        if self.thread is not None:
            self.thread.join()
        self.sample()
        self.stopped = True


class RunTimings:
    def __init__(self):
        self.init_seconds = None
        self.seconds_per_round_list = []
        self.eval_seconds_list = []
        self.failed_phase = None

    @contextmanager
    def measure(self, phase):
        if phase not in ("init", "round", "eval"):
            raise ValueError(f"Unsupported timing phase: {phase}")
        started = time.perf_counter()
        try:
            yield
        except BaseException:
            self.failed_phase = {"name": phase, "elapsed_seconds": time.perf_counter() - started}
            raise
        else:
            elapsed = time.perf_counter() - started
            if phase == "init":
                self.init_seconds = elapsed
            elif phase == "round":
                self.seconds_per_round_list.append(elapsed)
            else:
                self.eval_seconds_list.append(elapsed)


def json_safe(value):
    """Preserve partial failure records even if training produced NaN/Inf."""
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if hasattr(value, "item"):
        return json_safe(value.item())
    return value


def classify_error(error, training_started=False):
    if isinstance(error, KeyboardInterrupt):
        return "aborted"
    if isinstance(error, MemoryError) or type(error).__name__ == "OutOfMemoryError":
        return "oom"
    if "out of memory" in str(error).lower():
        return "oom"
    if isinstance(error, TimeoutError):
        return "timeout"
    return "crash" if training_started else "aborted"
