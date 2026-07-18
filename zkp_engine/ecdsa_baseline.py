"""
Traditional ECDSA/SHA-256 authentication baseline, benchmarked the same way as
the ZKP pipeline (see zkp_engine/zkp_wrapper.py + python_simulation/core/metrics_collector.py)
so results are directly comparable in the thesis's baseline comparison table.

This does NOT try to be a fair cryptographic replacement for the ZKP scheme --
it exists purely to produce timing numbers for "traditional auth" to contrast
against Groth16 proof generation/verification.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature


@dataclass
class ECDSAResult:
    success: bool
    malicious: bool
    keygen_time_ms: float
    sign_time_ms: float
    verify_time_ms: float
    total_time_ms: float
    node_id: str
    domain: str


def _now_ms() -> float:
    return time.perf_counter() * 1000.0


def generate_keypair(curve: ec.EllipticCurve = ec.SECP256R1()) -> tuple[Any, Any, float]:
    """Generate an ECDSA keypair. Returns (private_key, public_key, elapsed_ms)."""
    start = _now_ms()
    private_key = ec.generate_private_key(curve)
    public_key = private_key.public_key()
    elapsed_ms = _now_ms() - start
    return private_key, public_key, elapsed_ms


def sign_message(private_key: Any, message: bytes) -> tuple[bytes, float]:
    """Sign a message with ECDSA + SHA-256. Returns (signature, elapsed_ms)."""
    start = _now_ms()
    signature = private_key.sign(message, ec.ECDSA(hashes.SHA256()))
    elapsed_ms = _now_ms() - start
    return signature, elapsed_ms


def verify_message(public_key: Any, signature: bytes, message: bytes) -> tuple[bool, float]:
    """Verify an ECDSA signature. Returns (valid, elapsed_ms)."""
    start = _now_ms()
    try:
        public_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        valid = True
    except InvalidSignature:
        valid = False
    elapsed_ms = _now_ms() - start
    return valid, elapsed_ms


def run_ecdsa_auth(
    node_id: str,
    domain: str,
    payload: Dict[str, Any],
    *,
    malicious: bool = False,
) -> ECDSAResult:
    """
    Simulate one node's ECDSA authentication round-trip: keygen -> sign -> verify.

    To mirror how your ZKP malicious nodes submit a tampered commitment,
    a malicious node here signs a tampered payload but the RSU/verifier
    checks against the original expected message -- so verification should
    correctly fail, same intent as tamper_identity/tamper_mobility in
    vanet_module/circuit_io.py.
    """
    message = str(sorted(payload.items())).encode("utf-8")

    private_key, public_key, keygen_ms = generate_keypair()

    if malicious:
        tampered_payload = dict(payload)
        # tamper one field, same spirit as tamper_identity in circuit_io.py
        first_key = next(iter(tampered_payload))
        tampered_payload[first_key] = str(tampered_payload[first_key]) + "_tampered"
        sign_target = str(sorted(tampered_payload.items())).encode("utf-8")
    else:
        sign_target = message

    signature, sign_ms = sign_message(private_key, sign_target)
    valid, verify_ms = verify_message(public_key, signature, message)

    total_ms = keygen_ms + sign_ms + verify_ms

    return ECDSAResult(
        success=valid,
        malicious=malicious,
        keygen_time_ms=keygen_ms,
        sign_time_ms=sign_ms,
        verify_time_ms=verify_ms,
        total_time_ms=total_ms,
        node_id=node_id,
        domain=domain,
    )


def run_ecdsa_benchmark(
    num_nodes: int,
    malicious_ratio: float,
    domain: str = "baseline",
) -> Dict[str, Any]:
    """
    Run an ECDSA benchmark over num_nodes synthetic nodes, mirroring the
    node-count / malicious-ratio sweep used for the ZKP simulation, so the
    two can be plotted side by side.
    """
    import random

    num_malicious = int(round(num_nodes * malicious_ratio))
    malicious_flags = [True] * num_malicious + [False] * (num_nodes - num_malicious)
    random.shuffle(malicious_flags)

    results = []
    for i, is_malicious in enumerate(malicious_flags):
        node_id = f"{domain}_node_{i:03d}"
        payload = {"node_id": node_id, "nonce": random.randint(0, 10**9)}
        result = run_ecdsa_auth(node_id, domain, payload, malicious=is_malicious)
        results.append(result)

    keygen_times = [r.keygen_time_ms for r in results]
    sign_times = [r.sign_time_ms for r in results]
    verify_times = [r.verify_time_ms for r in results]
    total_times = [r.total_time_ms for r in results]

    def _mean(vals):
        return sum(vals) / len(vals) if vals else 0.0

    tp = sum(1 for r in results if r.malicious and not r.success)
    fn = sum(1 for r in results if r.malicious and r.success)
    fp = sum(1 for r in results if not r.malicious and not r.success)
    tn = sum(1 for r in results if not r.malicious and r.success)

    total = len(results)
    accuracy = (tp + tn) / total if total else 0.0
    far = fn / (fn + tp) if (fn + tp) else 0.0
    frr = fp / (fp + tn) if (fp + tn) else 0.0

    return {
        "domain": domain,
        "num_nodes": num_nodes,
        "malicious_ratio": malicious_ratio,
        "avg_keygen_time_ms": _mean(keygen_times),
        "avg_sign_time_ms": _mean(sign_times),
        "avg_verify_time_ms": _mean(verify_times),
        "avg_total_time_ms": _mean(total_times),
        "accuracy": accuracy,
        "far": far,
        "frr": frr,
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "raw_results": [r.__dict__ for r in results],
    }


if __name__ == "__main__":
    import json
    import sys

    num_nodes = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    ratio = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2

    summary = run_ecdsa_benchmark(num_nodes, ratio)
    # raw_results dropped from console print for readability; still in the dict
    printable = {k: v for k, v in summary.items() if k != "raw_results"}
    print(json.dumps(printable, indent=2))
