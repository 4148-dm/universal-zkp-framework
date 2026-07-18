"""
Central IoT gateway / verifier that validates ZKP proofs from sensor nodes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from iot_module.iot_node import SensorReading
from zkp_engine.interface import ProofResult


@dataclass
class IoTTransmission:
    node_id: str
    sensor_reading: SensorReading
    public_signals: Dict[str, Any]
    proof_accepted: bool
    proof_result: ProofResult


@dataclass
class IoTVerifierServer:
    """Simulated edge server performing proof validation before data ingestion."""

    server_id: str = "iot_verifier"
    accepted: List[IoTTransmission] = field(default_factory=list)
    rejected: List[IoTTransmission] = field(default_factory=list)

    def validate_transmission(
        self,
        node_id: str,
        reading: SensorReading,
        proof_result: ProofResult,
        public_payload: Dict[str, Any],
    ) -> IoTTransmission:

        print("=== IOT VERIFIER DEBUG ===")
        print("success =", proof_result.success)
        print("message =", proof_result.backend_message)
        print("proof_path =", proof_result.proof_path)
        print("public_path =", proof_result.public_path)


        transmission = IoTTransmission(
            node_id=node_id,
            sensor_reading=reading,
            public_signals=public_payload,
            proof_accepted=proof_result.success,
            proof_result=proof_result,
        )
        if proof_result.success:
            self.accepted.append(transmission)
        else:
            self.rejected.append(transmission)
        return transmission
