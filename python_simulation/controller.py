"""
Master simulation controller orchestrating IoT, VANET, and blockchain domains.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import FrozenSet

from blockchain_module.ledger import DistributedLedger
from iot_module.verifier import IoTVerifierServer
from python_simulation.core.metrics_collector import MetricsCollector
from python_simulation.core.network import EventDrivenNetwork
from python_simulation.core.entities import Message
from python_simulation.spawner import NodeSpawner
from vanet_module.roadside_verifier import RoadsideVerifier
from zkp_engine.snarkjs_backend import SnarkjsBackend
from python_simulation.core.metrics_collector import generate_confusion_matrix

@dataclass
class SimulationConfig:
    rounds: int = 5
    iot_nodes: int = 3
    vanet_nodes: int = 3
    blockchain_nodes: int = 3
    malicious_ratio: float = 0.2
    network_latency_ms: int = 25
    network_jitter_ms: int = 20
    enabled_domains: FrozenSet[str] = field(
        default_factory=lambda: frozenset({"iot", "vanet", "blockchain"})
    )


class SimulationController:
    """
    Runs event-driven multi-domain rounds:
    nodes generate proofs → network delivers messages → verifiers accept/reject.
    """

    def __init__(self, project_root: Path, config: SimulationConfig) -> None:
        self.project_root = project_root
        self.config = config
        self.run_id = uuid.uuid4().hex[:10]
        self.engine = SnarkjsBackend(project_root)
        self.metrics = MetricsCollector()
        self.network = EventDrivenNetwork(
            base_latency_ms=config.network_latency_ms,
            jitter_ms=config.network_jitter_ms,
        )
        self.spawner = NodeSpawner(self.engine)
        self.iot_verifier = IoTVerifierServer()
        self.rsu = RoadsideVerifier(rsu_id="rsu_main")
        self.ledger = DistributedLedger()

    def _log_delivery(self, msg: Message) -> None:
        logging.info("Delivered %s -> %s | %s", msg.src, msg.dst, msg.payload)

    def _send(self, src: str, dst: str, payload: dict) -> None:
        msg = Message(src=src, dst=dst, payload=payload, timestamp_ms=time.time() * 1000)
        self.network.send(msg, self.metrics, on_receive=self._log_delivery)

    def _record(self, result, malicious: bool) -> None:
        self.metrics.record_event(
            domain=result.domain,
            node_id=result.node_id,
            proof_result=result,
            metadata={
                "malicious": malicious
            },
        )

    def run_iot_round(self, fleet) -> None:
        if "iot" not in self.config.enabled_domains:
            return
        if not self.engine.is_circuit_ready("identity_verification"):
            logging.warning("Skipping IoT round: identity_verification not ready.")
            return
        for node in fleet.iot_nodes:
            payload, reading, proof = node.create_proof(self.run_id)
            self._send(node.node_id, self.iot_verifier.server_id, {"domain": "iot"})
            transmission = self.iot_verifier.validate_transmission(
                node.node_id,
                reading,
                proof,
                {"identity_commitment": payload["identity_commitment"]},
            )
            self._record(proof, node.is_malicious)
            logging.info(
                "IoT %s accepted=%s malicious=%s latency=%.1fms",
                node.node_id,
                transmission.proof_accepted,
                node.is_malicious,
                proof.total_crypto_time_ms,
            )

    def run_vanet_round(self, fleet) -> None:
        if "vanet" not in self.config.enabled_domains:
            return
        if not self.engine.is_circuit_ready("trust_verification"):
            logging.warning(
                "Skipping VANET round: trust_verification not ready. "
                "Run: python scripts/setup_vanet_blockchain.py"
            )
            return
        if not fleet.vehicles:
            return
        anchor = fleet.vehicles[0]
        for vehicle in fleet.vehicles:
            payload, proof = vehicle.create_proof(self.run_id)
            self._send(vehicle.node_id, self.rsu.rsu_id, {"domain": "vanet"})
            decision = self.rsu.verify_vehicle(vehicle, proof, reference=anchor)
            self._record(proof, vehicle.is_malicious)
            logging.info(
                "VANET %s accepted=%s dist=%.1fm malicious=%s",
                vehicle.node_id,
                decision.accepted,
                decision.distance_m,
                vehicle.is_malicious,
            )

    def run_blockchain_round(self, fleet) -> None:
        if "blockchain" not in self.config.enabled_domains:
            return
        if not self.engine.is_circuit_ready("transaction_validation"):
            logging.warning(
                "Skipping blockchain round: transaction_validation not ready. "
                "Run: python scripts/setup_vanet_blockchain.py"
            )
            return
        if len(fleet.blockchain_nodes) < 2:
            return
        for index, node in enumerate(fleet.blockchain_nodes):
            receiver = fleet.blockchain_nodes[(index + 1) % len(fleet.blockchain_nodes)].node_id
            tx, proof = node.create_proof_backed_transaction(receiver, self.run_id)
            self._send(node.node_id, "network", {"domain": "blockchain", "tx_id": tx.tx_id})
            self._record(proof, node.is_malicious)
            logging.info(
                "Blockchain %s tx=%s verified=%s malicious=%s",
                node.node_id,
                tx.tx_id,
                tx.zkp_verified,
                node.is_malicious,
            )

        proposer = fleet.blockchain_nodes[0]
        block = proposer.mine_block(self.ledger.tip.block_hash())
        all_valid = all(
            tx.zkp_verified 
            for tx in block.transactions
        )
        accepted = self.ledger.accept_block(block, all_valid)
        logging.info(
            "Block proposed by %s accepted=%s txs=%d",
            proposer.node_id,
            accepted,
            len(block.transactions),
        )

    def run(self) -> dict:
        readiness = self.spawner.available_domains(self.engine)
        logging.info("Circuit readiness: %s", readiness)
        logging.info("Enabled domains: %s", sorted(self.config.enabled_domains))

        fleet = self.spawner.spawn(
            self.config.iot_nodes if "iot" in self.config.enabled_domains else 0,
            self.config.vanet_nodes if "vanet" in self.config.enabled_domains else 0,
            self.config.blockchain_nodes if "blockchain" in self.config.enabled_domains else 0,
            self.config.malicious_ratio,
        )

        for round_index in range(self.config.rounds):
            logging.info("=== Round %d/%d ===", round_index + 1, self.config.rounds)
            self.run_iot_round(fleet)
            self.run_vanet_round(fleet)
            self.run_blockchain_round(fleet)

        summary = self.metrics.compute_summary()
        from python_simulation.core.metrics_collector import generate_confusion_matrix

        generate_confusion_matrix(
            self.metrics._events
        )
        summary["run_id"] = self.run_id
        summary["circuit_readiness"] = readiness
        summary["enabled_domains"] = sorted(self.config.enabled_domains)
        summary["config"] = {
            "rounds": self.config.rounds,
            "iot_nodes": self.config.iot_nodes,
            "vanet_nodes": self.config.vanet_nodes,
            "blockchain_nodes": self.config.blockchain_nodes,
            "malicious_ratio": self.config.malicious_ratio,
        }
        summary["ledger_length"] = len(self.ledger.chain)

        logs_dir = self.project_root / "logs"
        self.metrics.export_json(logs_dir / "metrics_detailed.json")
        self.metrics.export_csv(logs_dir / "metrics_records.csv")
        (logs_dir / "metrics_summary.json").write_text(
            json.dumps(summary, indent=2),
            encoding="utf-8",
        )
        return summary
