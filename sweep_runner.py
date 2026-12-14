"""
Sweep runner for the scale-up experiments (node count x malicious ratio).

Runs `python3 -m python_simulation.main` as a subprocess for each combination,
parses the "Simulation summary: {...}" line it prints, and appends the result
to a CSV -- so you don't have to manually copy numbers out of terminal
scrollback across dozens of runs.

Usage:
    python3 sweep_runner.py --domain vanet --node-counts 5 10 15 20 25 30 \
        --ratios 0.1 0.25 0.5 --rounds 20 --out results/vanet_sweep.csv

Safe to interrupt (Ctrl+C) and resume -- it appends, and skips any
(node_count, ratio) combination already present in the output CSV.
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

SUMMARY_RE = re.compile(r"Simulation summary:\s*(\{.*\})\s*$")

CSV_FIELDS = [
    "domain",
    "node_count",
    "malicious_ratio",
    "rounds",
    "total_verifications",
    "success_rate",
    "accuracy",
    "precision",
    "recall",
    "f1_score",
    "false_acceptance_rate",
    "false_rejection_rate",
    "avg_witness_time_ms",
    "avg_prove_time_ms",
    "avg_verify_time_ms",
    "avg_total_time_ms",
    "session_wall_time_sec",
    "run_id",
]


def parse_summary(stdout: str) -> Optional[Dict[str, Any]]:
    """Find the last 'Simulation summary: {...}' line and parse it as a dict."""
    match = None
    for line in stdout.splitlines():
        m = SUMMARY_RE.search(line)
        if m:
            match = m
    if match is None:
        return None
    try:
        return ast.literal_eval(match.group(1))
    except (ValueError, SyntaxError):
        return None


def already_done(csv_path: Path, node_count: int, ratio: float, domain: str) -> bool:
    if not csv_path.exists():
        return False
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if (
                row.get("domain") == domain
                and int(row.get("node_count", -1)) == node_count
                and abs(float(row.get("malicious_ratio", -1)) - ratio) < 1e-9
            ):
                return True
    return False


def append_result(csv_path: Path, row: Dict[str, Any]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in CSV_FIELDS})


def build_cmd(domain: str, node_count: int, ratio: float, rounds: int) -> List[str]:
    cmd = [sys.executable, "-m", "python_simulation.main", "--rounds", str(rounds)]
    for d in ("iot", "vanet", "blockchain"):
        cmd += [f"--{d}-nodes", str(node_count if d == domain else 0)]
    cmd += ["--malicious-ratio", str(ratio), "--no-plots"]
    return cmd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", required=True, choices=["iot", "vanet", "blockchain"])
    parser.add_argument("--node-counts", nargs="+", type=int, required=True)
    parser.add_argument("--ratios", nargs="+", type=float, required=True)
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--out", type=str, required=True)
    args = parser.parse_args()

    csv_path = Path(args.out)
    total = len(args.node_counts) * len(args.ratios)
    done = 0

    for ratio in args.ratios:
        for node_count in args.node_counts:
            done += 1
            if already_done(csv_path, node_count, ratio, args.domain):
                print(f"[{done}/{total}] SKIP (already done): domain={args.domain} nodes={node_count} ratio={ratio}")
                continue

            cmd = build_cmd(args.domain, node_count, ratio, args.rounds)
            print(f"[{done}/{total}] RUNNING: {' '.join(cmd)}")
            start = time.time()
            result = subprocess.run(cmd, capture_output=True, text=True)
            elapsed = time.time() - start
            print(f"    finished in {elapsed:.1f}s (returncode={result.returncode})")

            summary = parse_summary(result.stdout)
            if summary is None:
                print("    WARNING: could not parse summary, skipping this run's CSV row.")
                print("    --- last 40 lines of stdout ---")
                print("\n".join(result.stdout.splitlines()[-40:]))
                print("    --- stderr ---")
                print(result.stderr[-2000:])
                continue

            by_domain = summary.get("by_domain", {}).get(args.domain, {})
            row = {
                "domain": args.domain,
                "node_count": node_count,
                "malicious_ratio": ratio,
                "rounds": args.rounds,
                "total_verifications": by_domain.get("total_verifications", summary.get("total_verifications")),
                "success_rate": by_domain.get("success_rate", summary.get("success_rate")),
                "accuracy": by_domain.get("accuracy", summary.get("accuracy")),
                "precision": by_domain.get("precision", summary.get("precision")),
                "recall": by_domain.get("recall", summary.get("recall")),
                "f1_score": by_domain.get("f1_score", summary.get("f1_score")),
                "false_acceptance_rate": by_domain.get("false_acceptance_rate", summary.get("false_acceptance_rate")),
                "false_rejection_rate": by_domain.get("false_rejection_rate", summary.get("false_rejection_rate")),
                "avg_witness_time_ms": by_domain.get("avg_witness_time_ms", summary.get("avg_witness_time_ms")),
                "avg_prove_time_ms": by_domain.get("avg_prove_time_ms", summary.get("avg_prove_time_ms")),
                "avg_verify_time_ms": by_domain.get("avg_verify_time_ms", summary.get("avg_verify_time_ms")),
                "avg_total_time_ms": by_domain.get("avg_total_time_ms", summary.get("avg_total_time_ms")),
                "session_wall_time_sec": summary.get("session_wall_time_sec"),
                "run_id": summary.get("run_id"),
            }
            append_result(csv_path, row)
            print(f"    saved -> {csv_path}")

    print(f"\nDone. Results in {csv_path}")


if __name__ == "__main__":
    main()
