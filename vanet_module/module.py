"""
VANET domain facade.
"""

from __future__ import annotations

from typing import Any, Dict

from vanet_module.circuit_io import build_trust_input
from vanet_module.roadside_verifier import RoadsideVerifier
from vanet_module.vehicle_node import VehicleNode
from zkp_engine.interface import UniversalZKPEngine


class VANETModule:
    circuit_name = "trust_verification"

    def __init__(self, engine: UniversalZKPEngine) -> None:
        self.engine = engine

    def create_trust_payload(
        self,
        vehicle_private_id: int,
        nonce: int,
        pos_x: int,
        pos_y: int,
        speed: int,
    ) -> Dict[str, Any]:
        return build_trust_input(vehicle_private_id, nonce, pos_x, pos_y, speed)

    def verify_trust(self, payload: Dict[str, Any], **kwargs):
        return self.engine.generate_and_verify(
            self.circuit_name,
            payload,
            domain="vanet",
            **kwargs,
        )


    def spawn_vehicles(self, count: int, malicious_ratio: float = 0.0) -> list[VehicleNode]:
        import random

        malicious_count = int(count * malicious_ratio)

        malicious_indices = set(
            random.sample(
                range(count),
                malicious_count
            )
        )

        print(
            f"{count} nodes spawned | malicious nodes = {len(malicious_indices)}"
        )
        vehicles = []

        for index in range(count):
            vehicles.append(
                VehicleNode(
                    node_id=f"veh_{index:03d}",
                    vehicle_private_id=random.randint(100, 50_000),
                    engine=self.engine,
                    is_malicious=(index in malicious_indices),
                )
            )

        return vehicles

__all__ = ["VANETModule", "VehicleNode", "RoadsideVerifier"]
