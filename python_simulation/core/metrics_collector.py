
from __future__ import annotations

import copy
import json
import statistics
import time
from typing import Any, Dict, List, Optional

from zkp_engine.interface import ProofResult
from collections import defaultdict

# Research domains supported by the universal framework.
DOMAINS = ("iot", "vanet", "blockchain")


def _mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def _stdev(values: List[float]) -> float:
    """Sample standard deviation. Returns 0.0 if fewer than 2 samples (stdev undefined)."""
    if len(values) < 2:
        return 0.0
    return statistics.stdev(values)


def _safe_copy_metadata(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if metadata is None:
        return {}
    return copy.deepcopy(metadata)


def compute_detection_metrics(tp: int, fp: int, tn: int, fn: int) -> Dict[str, float]:
    """
    Convention: MALICIOUS = positive class.
      TP = malicious node correctly rejected (detected)
      FN = malicious node incorrectly accepted (missed detection)
      TN = honest node correctly accepted
      FP = honest node incorrectly rejected (false alarm)

    FAR = rate malicious nodes slip through as accepted = FN / (FN + TP)
    FRR = rate honest nodes get wrongly rejected        = FP / (FP + TN)
    """
    total = tp + fp + tn + fn
    accuracy = (tp + tn) / total if total else 0.0
    far = fn / (fn + tp) if (fn + tp) else 0.0
    frr = fp / (fp + tn) if (fp + tn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "accuracy": accuracy,
        "far": far,
        "frr": frr,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
    }


class MetricsCollector:
    def __init__(self) -> None:
        self._session_start_mono: float = time.monotonic()
        # Per-event verification records (defensive copies of inputs).
        self._events: List[Dict[str, Any]] = []
        # Latency samples per domain (ms), e.g. network or end-to-end delays.
        self._latencies: Dict[str, List[float]] = {d: [] for d in DOMAINS}
        # Message counters per domain and globally.
        self._messages_by_domain: Dict[str, int] = {d: 0 for d in DOMAINS}
        self._messages_total: int = 0

    @property
    def events(self):
        return self._events

    def record_event(
        self,
        domain: str,
        node_id: str,
        proof_result: ProofResult,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:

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
        Timing metrics include both mean and sample standard deviation across events.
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

        # Global confusion-matrix counts (malicious = positive class).
        global_tp = malicious_rejected            # malicious, correctly rejected
        global_fn = malicious_accepted             # malicious, incorrectly accepted
        global_fp = honest_rejected                 # honest, incorrectly rejected
        global_tn = honest_total - honest_rejected  # honest, correctly accepted

        global_detection = compute_detection_metrics(
            global_tp, global_fp, global_tn, global_fn
        )

        witness_times = [e["witness_time_ms"] for e in events]
        prove_times = [e["prove_time_ms"] for e in events]
        verify_times = [e["verify_time_ms"] for e in events]
        total_times = [e["total_time_ms"] for e in events]

        avg_witness_time_ms = _mean(witness_times)
        avg_prove_time_ms = _mean(prove_times)
        avg_verify_time_ms = _mean(verify_times)
        avg_total_time_ms = _mean(total_times)

        stdev_witness_time_ms = _stdev(witness_times)
        stdev_prove_time_ms = _stdev(prove_times)
        stdev_verify_time_ms = _stdev(verify_times)
        stdev_total_time_ms = _stdev(total_times)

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
            dom_honest_accepted = len(dom_honest) - dom_honest_rejected

            dom_detection = compute_detection_metrics(
                tp=dom_mal_rejected,
                fp=dom_honest_rejected,
                tn=dom_honest_accepted,
                fn=dom_mal_accepted,
            )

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
                # kept for backward compatibility with existing report code
                "false_acceptance_rate": dom_detection["far"],
                "false_rejection_rate": dom_detection["frr"],
                # detection metrics
                "accuracy": dom_detection["accuracy"],
                "precision": dom_detection["precision"],
                "recall": dom_detection["recall"],
                "f1_score": dom_detection["f1_score"],
                "confusion_matrix": {
                    "tp": dom_detection["tp"],
                    "fp": dom_detection["fp"],
                    "tn": dom_detection["tn"],
                    "fn": dom_detection["fn"],
                },
                # timing: mean + sample standard deviation
                "avg_witness_time_ms": _mean(dom_witness),
                "stdev_witness_time_ms": _stdev(dom_witness),
                "avg_prove_time_ms": _mean(dom_prove),
                "stdev_prove_time_ms": _stdev(dom_prove),
                "avg_verify_time_ms": _mean(dom_verify),
                "stdev_verify_time_ms": _stdev(dom_verify),
                "avg_total_time_ms": _mean(dom_total),
                "stdev_total_time_ms": _stdev(dom_total),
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
            # kept for backward compatibility with existing report code
            "false_acceptance_rate": global_detection["far"],
            "false_rejection_rate": global_detection["frr"],
            # detection metrics
            "accuracy": global_detection["accuracy"],
            "precision": global_detection["precision"],
            "recall": global_detection["recall"],
            "f1_score": global_detection["f1_score"],
            "confusion_matrix": {
                "tp": global_detection["tp"],
                "fp": global_detection["fp"],
                "tn": global_detection["tn"],
                "fn": global_detection["fn"],
            },
            # timing: mean + sample standard deviation across ALL events (all domains combined)
            "avg_witness_time_ms": avg_witness_time_ms,
            "stdev_witness_time_ms": stdev_witness_time_ms,
            "avg_prove_time_ms": avg_prove_time_ms,
            "stdev_prove_time_ms": stdev_prove_time_ms,
            "avg_verify_time_ms": avg_verify_time_ms,
            "stdev_verify_time_ms": stdev_verify_time_ms,
            "avg_total_time_ms": avg_total_time_ms,
            "stdev_total_time_ms": stdev_total_time_ms,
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

    def export_csv(self, file_path: str) -> None:
        import csv
        if not self._events:
            return
        fieldnames = [
            "domain",
            "node_id",
            "success",
            "malicious",
            "witness_time_ms",
            "prove_time_ms",
            "verify_time_ms",
            "total_time_ms",
            "circuit_name",
        ]
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
               f,
               fieldnames=fieldnames
            )
            writer.writeheader()
            for event in self._events:
                writer.writerow(
                    {
                        key: event.get(key)
                        for key in fieldnames
                    }
                )


def generate_confusion_matrix(events):
    domains = defaultdict(list)
    for event in events:
        domains[event["domain"]].append(
            {
                "actual":
                    event["malicious"],
                "predicted":
                    not event["success"]
            }
        )
    results = {}
    for domain, data in domains.items():
        TP = 0
        TN = 0
        FP = 0
        FN = 0
        for item in data:
            actual = item["actual"]
            detected = item["predicted"]
            if actual and detected:
                TP += 1
            elif actual and not detected:
                FN += 1
            elif not actual and detected:
                FP += 1
            elif not actual and not detected:
                TN += 1

        metrics = compute_detection_metrics(TP, FP, TN, FN)
        results[domain] = metrics

        print("\n==============================")
        print(domain.upper())
        print("==============================")
        print(
        """
                DETECTED     ACCEPTED
MALICIOUS       {}            {}
HONEST          {}            {}
        """.format(
            TP,
            FN,
            FP,
            TN
        ))
        print(
            "Accuracy: {:.4f}  |  FAR: {:.4f}  |  FRR: {:.4f}\n"
            "Precision: {:.4f}  |  Recall: {:.4f}  |  F1: {:.4f}".format(
                metrics["accuracy"], metrics["far"], metrics["frr"],
                metrics["precision"], metrics["recall"], metrics["f1_score"],
            )
        )
    return results
