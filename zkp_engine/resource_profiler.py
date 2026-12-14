"""
Resource profiling helper: measures peak RSS memory and average CPU usage of a
subprocess while it runs, via polling with psutil. Designed to wrap the
witness-generation subprocess call in zkp_engine/zkp_wrapper.py, since that's
the step most relevant to constrained IoT device feasibility.

Usage (see integration notes below):
    result, profile = run_with_profiling(cmd, cwd)
    # profile = {"peak_rss_mb": ..., "avg_cpu_percent": ..., "elapsed_ms": ...}
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import psutil


def run_with_profiling(
    cmd: List[str],
    cwd: Path,
    poll_interval_sec: float = 0.02,
) -> Tuple[subprocess.CompletedProcess, Dict[str, Any]]:
    """
    Run `cmd` as a subprocess, polling its RSS memory and CPU usage while it
    executes. Returns (completed_process, profile_dict).

    profile_dict contains:
        peak_rss_mb        - highest resident memory observed, in MB
        avg_cpu_percent     - average CPU utilization across samples
        max_cpu_percent     - peak single-sample CPU utilization
        num_samples         - how many polls were taken
        elapsed_ms          - wall-clock time for the whole subprocess
    """
    start = time.perf_counter()

    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        ps_proc = psutil.Process(proc.pid)
    except psutil.NoSuchProcess:
        ps_proc = None

    peak_rss_bytes = 0
    cpu_samples: List[float] = []

    # Prime cpu_percent (first call always returns 0.0 / meaningless baseline)
    if ps_proc is not None:
        try:
            ps_proc.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            ps_proc = None

    while proc.poll() is None:
        if ps_proc is not None:
            try:
                mem_info = ps_proc.memory_info()
                peak_rss_bytes = max(peak_rss_bytes, mem_info.rss)
                cpu_pct = ps_proc.cpu_percent(interval=None)
                if cpu_pct > 0.0:
                    cpu_samples.append(cpu_pct)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                ps_proc = None
        time.sleep(poll_interval_sec)

    stdout, stderr = proc.communicate()
    elapsed_ms = (time.perf_counter() - start) * 1000.0

    completed = subprocess.CompletedProcess(
        args=cmd,
        returncode=proc.returncode,
        stdout=stdout,
        stderr=stderr,
    )

    profile = {
        "peak_rss_mb": peak_rss_bytes / (1024 * 1024),
        "avg_cpu_percent": (sum(cpu_samples) / len(cpu_samples)) if cpu_samples else 0.0,
        "max_cpu_percent": max(cpu_samples) if cpu_samples else 0.0,
        "num_samples": len(cpu_samples),
        "elapsed_ms": elapsed_ms,
    }

    return completed, profile


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 resource_profiler.py <command> [args...]")
        sys.exit(1)

    cmd = sys.argv[1:]
    completed, profile = run_with_profiling(cmd, cwd=Path.cwd())
    print("STDOUT:", completed.stdout)
    print("STDERR:", completed.stderr)
    print("\n===== RESOURCE PROFILE =====")
    print(json.dumps(profile, indent=2))
