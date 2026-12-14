"""
Standalone snarkjs groth16 verify latency benchmark.
Run this SAME script, unmodified, on both your local machine and the cloud VM,
pointed at the same verification_key.json / proof.json / public.json, to get
a fair local-vs-cloud comparison for the RSU-offloading discussion.

Usage:
    python3 verify_benchmark.py <verification_key.json> <public.json> <proof.json> [num_runs]
"""
from __future__ import annotations

import json
import subprocess
import sys
import time


def run_verify(vkey_path: str, public_path: str, proof_path: str) -> tuple[bool, float]:
    """Run `snarkjs groth16 verify` once, return (ok, elapsed_ms)."""
    cmd = ["npx", "snarkjs", "groth16", "verify", vkey_path, public_path, proof_path]
    start = time.perf_counter()
    result = subprocess.run(cmd, capture_output=True, text=True)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    ok = result.returncode == 0
    return ok, elapsed_ms


def main() -> None:
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)

    vkey_path, public_path, proof_path = sys.argv[1], sys.argv[2], sys.argv[3]
    num_runs = int(sys.argv[4]) if len(sys.argv) > 4 else 10

    timings = []
    for i in range(num_runs):
        ok, elapsed_ms = run_verify(vkey_path, public_path, proof_path)
        timings.append(elapsed_ms)
        print(f"run {i+1}/{num_runs}: ok={ok}  {elapsed_ms:.2f} ms")

    avg_ms = sum(timings) / len(timings)
    min_ms = min(timings)
    max_ms = max(timings)

    summary = {
        "num_runs": num_runs,
        "avg_verify_time_ms": avg_ms,
        "min_verify_time_ms": min_ms,
        "max_verify_time_ms": max_ms,
        "all_timings_ms": timings,
    }
    print("\n===== SUMMARY =====")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
