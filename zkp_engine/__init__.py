"""
Universal ZKP engine — reusable Groth16 wrapper around Circom + snarkjs.
"""

from zkp_engine.circuit_paths import CircuitPaths, list_available_circuits, resolve_circuit
from zkp_engine.interface import ProofResult, UniversalZKPEngine
from zkp_engine.snarkjs_backend import SnarkjsBackend
from zkp_engine import zkp_wrapper
from zkp_engine.public_signals import read_public_signals

compile_circuit = zkp_wrapper.compile_circuit
generate_witness = zkp_wrapper.generate_witness
generate_proof = zkp_wrapper.generate_proof
verify_proof = zkp_wrapper.verify_proof

__all__ = [
    "CircuitPaths",
    "ProofResult",
    "UniversalZKPEngine",
    "SnarkjsBackend",
    "resolve_circuit",
    "list_available_circuits",
    "compile_circuit",
    "generate_witness",
    "generate_proof",
    "verify_proof",
    "read_public_signals",
]
