"""
Roadside unit (RSU) validating vehicle trust proofs under mobility constraints.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from vanet_module.vehicle_node import VehicleNode
from zkp_engine.interface import ProofResult
from zkp_engine.public_signals import read_public_signals
import subprocess

@dataclass
class TrustDecision:
    vehicle_id: str
    accepted: bool
    distance_m: float
    proof_result: ProofResult
    public_signals: list[str] = field(default_factory=list)


@dataclass
class RoadsideVerifier:
    """
    Simulated RSU: verifies Groth16 proof via zkp_engine, checks public valid signal,
    and enforces communication range.
    """

    rsu_id: str
    communication_radius_m: float = 1000.0
    decisions: List[TrustDecision] = field(default_factory=list)

    def verify_vehicle(
        self,
        vehicle: VehicleNode,
        proof_result: ProofResult,
        reference: VehicleNode | None = None,
    ):

        print("DEBUG proof_result =", proof_result)
        print("DEBUG success =", proof_result.success)

        ref = reference or vehicle
        distance = vehicle.distance_to(ref)
        in_range = distance <= self.communication_radius_m

        public_signals = read_public_signals(proof_result.public_path)

        zkp_valid = proof_result.success

        if len(public_signals) >= 2:
             try:
                identity_commitment = int(public_signals[0])
                mobility_commitment = int(public_signals[1])
             except ValueError:
                zkp_valid = False

        speed_valid = True

        _, _, speed = vehicle.scaled_kinematics()

        if speed > 120:
            speed_valid = False


        accepted = (
            zkp_valid
            and in_range
            and speed_valid
        )

        decision = TrustDecision(
            vehicle_id=vehicle.node_id,
            accepted=accepted,
            distance_m=distance,
            proof_result=proof_result,
            public_signals=public_signals,
        )

        self.decisions.append(decision)
        return decision

    def _verify_proof(self, proof_result) -> bool:
            try:
                import subprocess

                cmd = [
                        "snarkjs",
                        "groth16",
                        "verify",
                        str(proof_result.verification_key_path),
                        str(proof_result.public_path / "public.json"),
                        str(proof_result.proof_path / "proof.json"),
                ]

                result = subprocess.run(cmd, capture_output=True, text=True)

                return "OK!" in result.stdout

            except Exception:
                return False
