"""
Simulated IoT sensor node with ZKP-backed authentication before transmission.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from zkp_engine.interface import ProofResult, UniversalZKPEngine


@dataclass
class SensorReading:
    timestamp_ms: float
    temperature_c: float
    humidity_pct: float
    motion_detected: bool


@dataclass
class IoTNode:
    """
    Research IoT device: generates sensor data and proves device identity via ZKP
    without revealing the private device secret on the wire.
    """

    node_id: str
    device_secret: int
    engine: UniversalZKPEngine
    is_malicious: bool = False
    nonce: int = field(default_factory=lambda: random.randint(1, 9999))
    circuit_name: str = "identity_verification"
    readings: list[SensorReading] = field(default_factory=list)

    def generate_sensor_data(self) -> SensorReading:
        reading = SensorReading(
            timestamp_ms=time.time() * 1000,
            temperature_c=round(random.uniform(18.0, 38.0), 2),
            humidity_pct=round(random.uniform(20.0, 90.0), 2),
            motion_detected=random.random() < 0.15,
        )
        self.readings.append(reading)
        return reading


    def build_zkp_input(self) -> Dict[str, Any]:
        private_id = self.device_secret
        commitment = self.device_secret * self.device_secret + self.nonce

        if self.is_malicious:
            attack_type = random.choice([
                "identity_spoof",
                "commitment_tamper"
            ])
            if attack_type == "identity_spoof":
                private_id = random.randint(10000, 99999)
                commitment = private_id * private_id + self.nonce
            else:
                commitment += random.randint(1000, 9999)

        print("=== IOT DEBUG ===")
        print("private_id =", private_id)
        print("nonce =", self.nonce)
        print("commitment =", commitment)
        print("malicious =", self.is_malicious)

        return {
            "private_id": private_id,
            "nonce": self.nonce,
            "identity_commitment": commitment,
        }

    def build_zkp_input(self) -> Dict[str, Any]:
        private_id = self.device_secret
        commitment = self.device_secret * self.device_secret + self.nonce

        if self.is_malicious:
            attack_type = random.choice([
                "identity_spoof",
                "commitment_tamper"
            ])
            if attack_type == "identity_spoof":
                # Attacker doesn't know the real device_secret, submits a fake
                # private_id -- but commitment stays the ORIGINAL registered value,
                # so the circuit's private_id^2 + nonce recomputation won't match it.
                private_id = random.randint(10000, 99999)
            else:
                commitment += random.randint(1000, 9999)

        print("=== IOT DEBUG ===")
        print("private_id =", private_id)
        print("nonce =", self.nonce)
        print("commitment =", commitment)
        print("malicious =", self.is_malicious)

        return {
            "private_id": private_id,
            "nonce": self.nonce,
            "identity_commitment": commitment,
        }

    def create_proof(self, run_id: str):
        reading = self.generate_sensor_data()

        payload = self.build_zkp_input()

        print("INPUT PAYLOAD:", payload)
        print("ZKP INPUT DEBUG:", payload)

        result = self.engine.generate_and_verify(
             self.circuit_name,
             payload,
             run_id=run_id,
             domain="iot",
             node_id=self.node_id,
        )

        result.malicious = self.is_malicious

        return payload, reading, result
