"""
Entry point for the universal multi-domain ZKP simulation framework.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from python_simulation.controller import SimulationConfig, SimulationController
from python_simulation.visualization import plot_from_metrics, plot_scalability


def setup_logging(project_root: Path) -> None:
    logs_dir = project_root / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    if logging.getLogger().handlers:
        return
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(logs_dir / "simulation.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def _resolve_domains(args: argparse.Namespace) -> frozenset[str]:
    if args.iot_only:
        return frozenset({"iot"})
    if args.vanet_only:
        return frozenset({"vanet"})
    if args.blockchain_only:
        return frozenset({"blockchain"})
    return frozenset({"iot", "vanet", "blockchain"})


def run_scalability_experiment(project_root: Path, rounds: int, scale_points: list[int]) -> None:
    results = []
    for total_nodes in scale_points:
        per_domain = max(1, total_nodes // 3)
        config = SimulationConfig(
            rounds=rounds,
            iot_nodes=per_domain,
            vanet_nodes=per_domain,
            blockchain_nodes=per_domain,
            malicious_ratio=0.15,
        )
        summary = SimulationController(project_root, config).run()
        results.append(summary)
    out = project_root / "logs" / "scalability_results.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    plot_scalability(out, project_root / "logs" / "plots")


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    setup_logging(project_root)

    parser = argparse.ArgumentParser(
        description="Multi-domain ZKP simulation (IoT + VANET + Blockchain)."
    )
    parser.add_argument("--rounds", type=int, default=3, help="Simulation rounds per domain.")
    parser.add_argument("--iot-nodes", type=int, default=3)
    parser.add_argument("--vanet-nodes", type=int, default=3)
    parser.add_argument("--blockchain-nodes", type=int, default=3)
    parser.add_argument("--malicious-ratio", type=float, default=0.2)
    parser.add_argument("--scalability", action="store_true")
    parser.add_argument("--no-plots", action="store_true")

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--iot-only", action="store_true", help="Run IoT domain only.")
    mode.add_argument("--vanet-only", action="store_true", help="Run VANET domain only.")
    mode.add_argument("--blockchain-only", action="store_true", help="Run blockchain domain only.")

    args = parser.parse_args()
    enabled = _resolve_domains(args)

    if args.scalability:
        run_scalability_experiment(project_root, args.rounds, [9, 15, 30, 60])
        return

    iot_nodes = args.iot_nodes if "iot" in enabled else 0
    vanet_nodes = args.vanet_nodes if "vanet" in enabled else 0
    blockchain_nodes = args.blockchain_nodes if "blockchain" in enabled else 0

    config = SimulationConfig(
        rounds=args.rounds,
        iot_nodes=iot_nodes,
        vanet_nodes=vanet_nodes,
        blockchain_nodes=blockchain_nodes,
        malicious_ratio=args.malicious_ratio,
        enabled_domains=enabled,
    )
    summary = SimulationController(project_root, config).run()
    logging.info("Simulation summary: %s", summary)

    if not args.no_plots:
        metrics_path = project_root / "logs" / "metrics_detailed.json"
        if metrics_path.exists():
            paths = plot_from_metrics(metrics_path, project_root / "logs" / "plots")
            logging.info("Generated plots: %s", paths)


if __name__ == "__main__":
    main()
