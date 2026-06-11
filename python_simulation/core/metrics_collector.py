"""
Passive analytics layer for multi-domain ZKP simulation (IoT, VANET, Blockchain).

Collects ProofResult and simulation telemetry passed in by the controller.
Does not execute ZKP, blockchain, or network simulation logic.
"""

from __future__ import annotations

import copy
import json
import time
from typing import Any, Dict, List, Optional

from zkp_engine.interface import ProofResult

# Research domains supported by the universal framework.
DOMAINS = ("iot", "vanet", "blockchain")


def _mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _safe_copy_metadata(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if metadata is None:
        return {}
    return copy.deepcopy(metadata)


class MetricsCollector:
    """
    In-memory metrics aggregator for thesis experiments.

    Plug into python_simulation/controller.py by calling record_event,
    record_latency, and record_message after each simulation step, then
    compute_summary() / export_json() at the end of a run.
    """

    def __init__(self) -> None:
        self._session_start_mono: float = time.monotonic()

        # Per-event verification records (defensive copies of inputs).
        self._events: List[Dict[str, Any]] = []

        # Latency samples per domain (ms), e.g. network or end-to-end delays.
        self._latencies: Dict[str, List[float]] = {d: [] for d in DOMAINS}

        # Message counters per domain and globally.
        self._messages_by_domain: Dict[str, int] = {d: 0 for d in DOMAINS}
        self._messages_total: int = 0

    def record_event(
        self,
        domain: str,
        node_id: str,
        proof_result: ProofResult,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Record one ZKP verification outcome from a simulated node.

        domain: iot | vanet | blockchain
        proof_result: Groth16 pipeline outcome from zkp_engine (read-only).
        metadata: optional simulation context (malicious flag, tx_id, etc.).
        """
        domain_key = (domain or proof_result.domain or "unknown").lower()
        meta = _safe_copy_metadata(metadata)

        malicious = bool(
            proof_result.malicious or meta.get("malicious", False)
        )
        witness_ms = float(proof_result.witness_time_ms)
        prove_ms = float(proof_result.prove_time_ms)
        verify_ms = float(proof_result.verify_time_ms)
        total_ms = witness_ms + prove_ms + verify_ms
        if total_ms <= 0.0 and proof_result.verification_time_ms > 0.0:
            total_ms = float(proof_result.verification_time_ms)

        self._events.append(
            {
                "domain": domain_key,
                "node_id": str(node_id or proof_result.node_id),
                "success": bool(proof_result.success),
                "malicious": malicious,
                "witness_time_ms": witness_ms,
                "prove_time_ms": prove_ms,
                "verify_time_ms": verify_ms,
                "total_time_ms": total_ms,
                "circuit_name": str(proof_result.circuit_name),
                "metadata": meta,
            }
        )

    def record_latency(self, domain: str, latency_ms: float) -> None:
        """Record an auxiliary latency sample (network, RSU, block propagation, etc.)."""
        domain_key = (domain or "unknown").lower()
        if domain_key not in self._latencies:
            self._latencies[domain_key] = []
        self._latencies[domain_key].append(float(latency_ms))

    def record_message(self, domain: str) -> None:
        """Increment communication overhead counter for a domain."""
        domain_key = (domain or "unknown").lower()
        if domain_key not in self._messages_by_domain:
            self._messages_by_domain[domain_key] = 0
        self._messages_by_domain[domain_key] += 1
        self._messages_total += 1

    def compute_summary(self) -> Dict[str, Any]:
        """
        Aggregate all collected metrics for JSON export and thesis tables.

        Returns global stats plus per-domain breakdown (IoT, VANET, Blockchain).
        """
        events = copy.deepcopy(self._events)
        total_verifications = len(events)

        global_successes = sum(1 for e in events if e["success"])
        global_success_rate = (
            global_successes / total_verifications if total_verifications else 0.0
        )

        malicious_accepted = sum(
            1 for e in events if e["malicious"] and e["success"]
        )
        malicious_rejected = sum(
            1 for e in events if e["malicious"] and not e["success"]
        )

        honest_total = sum(1 for e in events if not e["malicious"])
        honest_rejected = sum(
            1 for e in events if not e["malicious"] and not e["success"]
        )
        malicious_total = sum(1 for e in events if e["malicious"])

        # FAR: share of malicious attempts incorrectly accepted.
        false_acceptance_rate = (
            malicious_accepted / malicious_total if malicious_total else 0.0
        )
        # FRR: share of honest attempts incorrectly rejected.
        false_rejection_rate = (
            honest_rejected / honest_total if honest_total else 0.0
        )

        witness_times = [e["witness_time_ms"] for e in events]
        prove_times = [e["prove_time_ms"] for e in events]
        verify_times = [e["verify_time_ms"] for e in events]
        total_times = [e["total_time_ms"] for e in events]

        avg_witness_time_ms = _mean(witness_times)
        avg_prove_time_ms = _mean(prove_times)
        avg_verify_time_ms = _mean(verify_times)
        avg_total_time_ms = _mean(total_times)

        # Throughput estimate: verifications per second from summed crypto time.
        crypto_seconds = sum(total_times) / 1000.0
        throughput_proofs_per_sec = (
            total_verifications / crypto_seconds if crypto_seconds > 0.0 else 0.0
        )

        wall_seconds = max(time.monotonic() - self._session_start_mono, 1e-9)
        throughput_wall_proofs_per_sec = (
            total_verifications / wall_seconds if total_verifications else 0.0
        )

        by_domain: Dict[str, Dict[str, Any]] = {}
        seen_domains = sorted({e["domain"] for e in events} | set(DOMAINS))

        for domain_key in seen_domains:
            domain_events = [e for e in events if e["domain"] == domain_key]
            count = len(domain_events)
            successes = sum(1 for e in domain_events if e["success"])
            dom_malicious = [e for e in domain_events if e["malicious"]]
            dom_honest = [e for e in domain_events if not e["malicious"]]

            dom_mal_accepted = sum(1 for e in dom_malicious if e["success"])
            dom_mal_rejected = sum(1 for e in dom_malicious if not e["success"])
            dom_honest_rejected = sum(1 for e in dom_honest if not e["success"])

            dom_witness = [e["witness_time_ms"] for e in domain_events]
            dom_prove = [e["prove_time_ms"] for e in domain_events]
            dom_verify = [e["verify_time_ms"] for e in domain_events]
            dom_total = [e["total_time_ms"] for e in domain_events]
            dom_crypto_s = sum(dom_total) / 1000.0

            by_domain[domain_key] = {
                "total_verifications": count,
                "success_rate": successes / count if count else 0.0,
                "malicious_accepted": dom_mal_accepted,
                "malicious_rejected": dom_mal_rejected,
                "false_acceptance_rate": (
                    dom_mal_accepted / len(dom_malicious) if dom_malicious else 0.0
                ),
                "false_rejection_rate": (
                    dom_honest_rejected / len(dom_honest) if dom_honest else 0.0
                ),
                "avg_witness_time_ms": _mean(dom_witness),
                "avg_prove_time_ms": _mean(dom_prove),
                "avg_verify_time_ms": _mean(dom_verify),
                "avg_total_time_ms": _mean(dom_total),
                "communication_overhead_messages": self._messages_by_domain.get(
                    domain_key, 0
                ),
                "throughput_proofs_per_sec": (
                    count / dom_crypto_s if dom_crypto_s > 0.0 else 0.0
                ),
                "avg_latency_ms": _mean(
                    copy.deepcopy(self._latencies.get(domain_key, []))
                ),
            }

        return {
            "total_verifications": total_verifications,
            "success_rate": global_success_rate,
            "success_rate_by_domain": {
                d: by_domain.get(d, {}).get("success_rate", 0.0) for d in seen_domains
            },
            "malicious_accepted": malicious_accepted,
            "malicious_rejected": malicious_rejected,
            "false_acceptance_rate": false_acceptance_rate,
            "false_rejection_rate": false_rejection_rate,
            "avg_witness_time_ms": avg_witness_time_ms,
            "avg_prove_time_ms": avg_prove_time_ms,
            "avg_verify_time_ms": avg_verify_time_ms,
            "avg_total_time_ms": avg_total_time_ms,
            "communication_overhead_messages": self._messages_total,
            "communication_overhead_by_domain": copy.deepcopy(
                self._messages_by_domain
            ),
            "throughput_proofs_per_sec": throughput_proofs_per_sec,
            "throughput_wall_proofs_per_sec": throughput_wall_proofs_per_sec,
            "session_wall_time_sec": wall_seconds,
            "by_domain": by_domain,
        }

    def export_json(self, file_path: str) -> None:
        """Write summary and raw event log to a JSON file."""
        payload = {
            "summary": self.compute_summary(),
            "events": copy.deepcopy(self._events),
            "latencies_by_domain": copy.deepcopy(self._latencies),
        }
        path = file_path
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
