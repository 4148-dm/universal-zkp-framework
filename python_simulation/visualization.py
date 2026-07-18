"""
Matplotlib plots for thesis metrics (latency, proof overhead, scalability).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt


def plot_from_metrics(metrics_json: Path, output_dir: Path) -> list[Path]:
    """
    Generate latency and domain comparison plots from metrics_detailed.json.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    data = json.loads(metrics_json.read_text(encoding="utf-8"))
    records = data.get("records", [])
    if not records:
        return []

    generated: list[Path] = []

    domains = sorted({r["domain"] for r in records})
    prove_times = []
    verify_times = []
    total_times = []
    for domain in domains:
        subset = [r for r in records if r["domain"] == domain]
        prove_times.append(sum(r["prove_time_ms"] for r in subset) / len(subset))
        verify_times.append(sum(r["verify_time_ms"] for r in subset) / len(subset))
        total_times.append(sum(r["total_time_ms"] for r in subset) / len(subset))

    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(domains))
    width = 0.25
    ax.bar([i - width for i in x], prove_times, width=width, label="Prove")
    ax.bar(x, verify_times, width=width, label="Verify")
    ax.bar([i + width for i in x], total_times, width=width, label="Total")
    ax.set_xticks(list(x))
    ax.set_xticklabels(domains)
    ax.set_ylabel("Time (ms)")
    ax.set_title("ZKP Latency by Domain")
    ax.legend()
    path1 = output_dir / "latency_by_domain.png"
    fig.tight_layout()
    fig.savefig(path1, dpi=150)
    plt.close(fig)
    generated.append(path1)

    fig2, ax2 = plt.subplots(figsize=(8, 5))
    totals = [r["total_time_ms"] for r in records]
    ax2.plot(range(len(totals)), totals, marker="o", linewidth=1)
    ax2.set_xlabel("Verification index")
    ax2.set_ylabel("Total crypto time (ms)")
    ax2.set_title("Verification Latency Timeline")
    path2 = output_dir / "latency_timeline.png"
    fig2.tight_layout()
    fig2.savefig(path2, dpi=150)
    plt.close(fig2)
    generated.append(path2)

    return generated


def plot_scalability(scalability_json: Path, output_dir: Path) -> Path | None:
    """Plot avg verification time vs node count from scalability_results.json."""
    if not scalability_json.exists():
        return None
    rows: list[dict[str, Any]] = json.loads(scalability_json.read_text(encoding="utf-8"))
    if not rows:
        return None

    node_counts = []
    avg_times = []
    for row in rows:
        cfg = row.get("config", {})
        nodes = cfg.get("iot_nodes", 0) + cfg.get("vanet_nodes", 0) + cfg.get("blockchain_nodes", 0)
        node_counts.append(nodes)
        avg_times.append(row.get("avg_verification_time_ms", 0))

    output_dir.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(node_counts, avg_times, marker="s", color="#2a6fbb")
    ax.set_xlabel("Total simulated nodes")
    ax.set_ylabel("Avg verification time (ms)")
    ax.set_title("Scalability: Nodes vs ZKP Latency")
    path = output_dir / "scalability_nodes_vs_latency.png"
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
