"""
Simulated VANET vehicle with mobility and ZKP trust attestation.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from vanet_module.circuit_io import build_trust_input
from zkp_engine.interface import ProofResult, UniversalZKPEngine


@dataclass
class Position:
    x: float
    y: float
    speed_kmh: float
    heading_deg: float


@dataclass
class VehicleNode:
    """
    Mobile node that proves vehicle identity + position/speed binding via
    trust_verification.circom before RSU validation.
    """

    node_id: str
    vehicle_private_id: int
    engine: UniversalZKPEngine
    is_malicious: bool = False
    circuit_name: str = "trust_verification"
    nonce: int = field(default_factory=lambda: random.randint(1, 999_999))
    position: Position = field(
        default_factory=lambda: Position(
            x=random.uniform(0, 1000),
            y=random.uniform(0, 1000),
            speed_kmh=random.uniform(20, 120),
            heading_deg=random.uniform(0, 360),
        )
    )

    def move(self, delta_s: float = 1.0) -> Position:
        radians = math.radians(self.position.heading_deg)
        distance_m = (self.position.speed_kmh / 3.6) * delta_s
        self.position.x += math.cos(radians) * distance_m
        self.position.y += math.sin(radians) * distance_m
        self.position.heading_deg = (self.position.heading_deg + random.uniform(-5, 5)) % 360
        return self.position

    def scaled_kinematics(self) -> tuple[int, int, int]:
        """Integer field elements matching the Circom mobility binding."""
        return (
            int(round(self.position.x)),
            int(round(self.position.y)),
            int(round(self.position.speed_kmh)),
        )


    def build_zkp_input(self) -> Dict[str, Any]:

        pos_x, pos_y, speed = self.scaled_kinematics()


        from vanet_module.circuit_io import (
            identity_commitment,
            mobility_commitment,
        )


        id_commit = identity_commitment(
            self.vehicle_private_id,
            self.nonce
        )

        mob_commit = mobility_commitment(
            pos_x,
            pos_y,
            speed
        )

        print("\n========================")
        print("NODE:", self.node_id)
        print("MALICIOUS:", self.is_malicious)
        print("vehicle_private_id =", self.vehicle_private_id)
        print("nonce =", self.nonce)
        print("pos_x =", pos_x)
        print("pos_y =", pos_y)
        print("speed =", speed)
        print("identity_commitment =", id_commit)
        print("mobility_commitment =", mob_commit)
        print("========================\n")
        # ------------------------------
        # MALICIOUS ATTACK
        # ------------------------------

        if self.is_malicious:

            attack_type = random.choice([
                "identity_attack",
                "mobility_attack"
            ])


            if attack_type == "identity_attack":

                id_commit += random.randint(
                    1000,
                    5000
                )


            elif attack_type == "mobility_attack":

                mob_commit += random.randint(
                    1000,
                    5000
                )

        return {

            "vehicle_private_id": self.vehicle_private_id,

            "nonce": self.nonce,

            "pos_x": pos_x,

            "pos_y": pos_y,

            "speed": speed,


            "identity_commitment": id_commit,

            "mobility_commitment": mob_commit,
        }
    def create_proof(self, run_id: str) -> Tuple[Dict[str, Any], ProofResult]:
        self.move()
        self.nonce = random.randint(1, 999_999)
        payload = self.build_zkp_input()
        result = self.engine.generate_and_verify(
            self.circuit_name,
            payload,
            run_id=run_id,
            domain="vanet",
            node_id=self.node_id,
        )
        result.malicious = self.is_malicious
        return payload, result

    def distance_to(self, other: "VehicleNode") -> float:
        dx = self.position.x - other.position.x
        dy = self.position.y - other.position.y
        return math.hypot(dx, dy)
