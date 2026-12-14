"""
Parse a saved simulation stdout log (captured via `| tee run.log`) and append
its per-domain summary to a results CSV -- for runs launched directly via
`python3 -m python_simulation.main`, rather than through sweep_runner.py.

Usage:
    python3 -m python_simulation.main --iot-nodes 30 --vanet-nodes 30 \
        --blockchain-nodes 30 --malicious-ratio 0.1 --rounds 20 | tee run.log

    python3 parse_run_log.py run.log --out results/multi_domain_runs.csv
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
from pathlib import Path
from typing import Any, Dict

SUMMARY_RE = re.compile(r"Simulation summary:\s*(\{.*\})\s*$")

CSV_FIELDS = [
    "log_file",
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


def parse_summary(log_text: str) -> Dict[str, Any]:
    match = None
    for line in log_text.splitlines():
        m = SUMMARY_RE.search(line)
        if m:
            match = m
    if match is None:
        raise ValueError("No 'Simulation summary: {...}' line found in log file.")
    return ast.literal_eval(match.group(1))


def append_result(csv_path: Path, row: Dict[str, Any]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in CSV_FIELDS})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("log_file", type=str)
    parser.add_argument("--out", type=str, required=True)
    args = parser.parse_args()

    log_path = Path(args.log_file)
    summary = parse_summary(log_path.read_text(encoding="utf-8"))

    config = summary.get("config", {})
    ratio = config.get("malicious_ratio")
    rounds = config.get("rounds")

    node_counts = {
        "iot": config.get("iot_nodes", 0),
        "vanet": config.get("vanet_nodes", 0),
        "blockchain": config.get("blockchain_nodes", 0),
    }

    csv_path = Path(args.out)
    rows_written = 0

    for domain, node_count in node_counts.items():
        if node_count == 0:
            continue  # domain wasn't run, skip
        by_domain = summary.get("by_domain", {}).get(domain, {})
        row = {
            "log_file": str(log_path),
            "domain": domain,
            "node_count": node_count,
            "malicious_ratio": ratio,
            "rounds": rounds,
            "total_verifications": by_domain.get("total_verifications"),
            "success_rate": by_domain.get("success_rate"),
            "accuracy": by_domain.get("accuracy"),
            "precision": by_domain.get("precision"),
            "recall": by_domain.get("recall"),
            "f1_score": by_domain.get("f1_score"),
            "false_acceptance_rate": by_domain.get("false_acceptance_rate"),
            "false_rejection_rate": by_domain.get("false_rejection_rate"),
            "avg_witness_time_ms": by_domain.get("avg_witness_time_ms"),
            "avg_prove_time_ms": by_domain.get("avg_prove_time_ms"),
            "avg_verify_time_ms": by_domain.get("avg_verify_time_ms"),
            "avg_total_time_ms": by_domain.get("avg_total_time_ms"),
            "session_wall_time_sec": summary.get("session_wall_time_sec"),
            "run_id": summary.get("run_id"),
        }
        append_result(csv_path, row)
        rows_written += 1
        print(f"Saved {domain} row -> {csv_path}")

    print(f"\nDone. {rows_written} row(s) appended to {csv_path}")


if __name__ == "__main__":
    main()
