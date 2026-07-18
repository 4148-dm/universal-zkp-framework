from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict


@dataclass
class ProofResult:
    """Outcome of a full or partial ZKP pipeline invocation."""

    success: bool
    proof_path: Path | None
    public_path: Path | None
    verification_time_ms: float
    backend_message: str
    witness_time_ms: float = 0.0
    prove_time_ms: float = 0.0
    verify_time_ms: float = 0.0
    domain: str = ""
    node_id: str = ""
    circuit_name: str = ""
    malicious: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_crypto_time_ms(self) -> float:
        return self.witness_time_ms + self.prove_time_ms + self.verify_time_ms


class UniversalZKPEngine:
    """Domain-agnostic interface used by blockchain, IoT, and VANET modules."""

    def generate_and_verify(
        self,
        circuit_name: str,
        input_payload: Dict[str, Any],
        *,
        run_id: str = "default",
        domain: str = "",
        node_id: str = "",
    ) -> ProofResult:
        raise NotImplementedError

    def is_circuit_ready(self, circuit_name: str) -> bool:
        raise NotImplementedError
