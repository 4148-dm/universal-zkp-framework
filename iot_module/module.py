"""
IoT domain facade — preserves backward-compatible helpers and exports nodes.
"""

from __future__ import annotations

from typing import Any, Dict

from iot_module.iot_node import IoTNode
from iot_module.verifier import IoTVerifierServer
from zkp_engine.interface import UniversalZKPEngine


class IoTModule:
    circuit_name = "identity_verification"

    def __init__(self, engine: UniversalZKPEngine) -> None:
        self.engine = engine

    def create_auth_payload(self, device_secret: int, nonce: int) -> Dict[str, Any]:
        commitment = device_secret * device_secret + nonce
        return {
            "private_id": device_secret,
            "nonce": nonce,
            "identity_commitment": commitment,
        }

    def verify_device(self, payload: Dict[str, Any], **kwargs):
        return self.engine.generate_and_verify(
            self.circuit_name,
            payload,
            domain="iot",
            **kwargs,
        )

    def spawn_nodes(self, count: int, malicious_ratio: float = 0.0) -> list[IoTNode]:
        import random

        nodes = []
        for index in range(count):
            nodes.append(
                IoTNode(
                    node_id=f"iot_{index:03d}",
                    device_secret=random.randint(10, 999),
                    engine=self.engine,
                    is_malicious=random.random() < malicious_ratio,
                )
            )
        return nodes


__all__ = ["IoTModule", "IoTNode", "IoTVerifierServer"]
