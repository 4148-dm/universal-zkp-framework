from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from zkp_engine.circuit_paths import resolve_circuit
from zkp_engine.interface import ProofResult, UniversalZKPEngine
from zkp_engine import zkp_wrapper


class SnarkjsBackend(UniversalZKPEngine):
    """
    Groth16 backend delegating to zkp_wrapper (witness → prove → verify).
    Uses per-run output directories so existing root-level proof artifacts are
    preserved.
    """

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root

    def is_circuit_ready(self, circuit_name: str) -> bool:
        return resolve_circuit(self.project_root, circuit_name) is not None

    def generate_and_verify(
        self,
        circuit_name: str,
        input_payload: Dict[str, Any],
        *,
        run_id: str = "default",
        domain: str = "",
        node_id: str = "",
    ) -> ProofResult:
        paths = resolve_circuit(self.project_root, circuit_name)
        if paths is None:
            return ProofResult(
                success=False,
                proof_path=None,
                public_path=None,
                verification_time_ms=0.0,
                backend_message=(
                    f"Circuit '{circuit_name}' is not ready. "
                    "Compile and run trusted setup, or use an available circuit."
                ),
                domain=domain,
                node_id=node_id,
                circuit_name=circuit_name,
            )

        output_dir = paths.simulation_output_dir(f"{run_id}_{node_id or 'node'}")

        try:
            print("INPUT PAYLOAD:", input_payload)
            witness_path, witness_ms, witness_resource_profile = zkp_wrapper.generate_witness(
                paths, input_payload, output_dir
            )
            proof_path, public_path, prove_ms = zkp_wrapper.generate_proof(
                paths, witness_path, output_dir
            )
            ok, verify_ms, message = zkp_wrapper.verify_proof(
                paths, proof_path, public_path
            )
        except zkp_wrapper.ZKPWrapperError as exc:
            return ProofResult(
                success=False,
                proof_path=None,
                public_path=None,
                verification_time_ms=0.0,
                backend_message=str(exc),
                domain=domain,
                node_id=node_id,
                circuit_name=circuit_name,
            )

        total_ms = witness_ms + prove_ms + verify_ms
        return ProofResult(
            success=ok,
            proof_path=proof_path,
            public_path=public_path,
            verification_time_ms=total_ms,
            backend_message=message,
            witness_time_ms=witness_ms,
            prove_time_ms=prove_ms,
            verify_time_ms=verify_ms,
            domain=domain,
            node_id=node_id,
            circuit_name=circuit_name,
            extra={"witness_resource_profile": witness_resource_profile},
        )
