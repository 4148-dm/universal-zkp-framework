from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from statistics import mean
from typing import Any, Dict, List


@dataclass
class VerificationRecord:
    domain: str
    node_id: str
    success: bool
    malicious: bool
    witness_time_ms: float
    prove_time_ms: float
    verify_time_ms: float
    total_time_ms: float
    circuit_name: str = ""


@dataclass
class MetricsCollector:
    """Aggregates simulation and ZKP timing for thesis experiments."""

    records: List[VerificationRecord] = field(default_factory=list)
    messages_sent: int = 0
    malicious_rejected: int = 0
    malicious_accepted: int = 0

    def record_message(self) -> None:
        self.messages_sent += 1

    def record_proof_result(
        self,
        *,
        domain: str,
        node_id: str,
        success: bool,
        malicious: bool,
        witness_time_ms: float,
        prove_time_ms: float,
        verify_time_ms: float,
        circuit_name: str = "",
    ) -> None:
        total = witness_time_ms + prove_time_ms + verify_time_ms
        self.records.append(
            VerificationRecord(
                domain=domain,
                node_id=node_id,
                success=success,
                malicious=malicious,
                witness_time_ms=witness_time_ms,
                prove_time_ms=prove_time_ms,
                verify_time_ms=verify_time_ms,
                total_time_ms=total,
                circuit_name=circuit_name,
            )
        )
        if malicious and not success:
            self.malicious_rejected += 1
        if malicious and success:
            self.malicious_accepted += 1

    def summary(self) -> Dict[str, Any]:
        total = len(self.records)
        successes = sum(1 for r in self.records if r.success)
        by_domain: Dict[str, Dict[str, Any]] = {}
        for domain in sorted({r.domain for r in self.records}):
            domain_records = [r for r in self.records if r.domain == domain]
            by_domain[domain] = {
                "count": len(domain_records),
                "success_rate": sum(1 for r in domain_records if r.success) / len(domain_records),
                "avg_total_time_ms": mean(r.total_time_ms for r in domain_records),
                "avg_prove_time_ms": mean(r.prove_time_ms for r in domain_records),
                "avg_verify_time_ms": mean(r.verify_time_ms for r in domain_records),
            }

        return {
            "total_verifications": total,
            "success_rate": successes / total if total else 0.0,
            "avg_verification_time_ms": mean(r.total_time_ms for r in self.records) if self.records else 0.0,
            "avg_witness_time_ms": mean(r.witness_time_ms for r in self.records) if self.records else 0.0,
            "avg_prove_time_ms": mean(r.prove_time_ms for r in self.records) if self.records else 0.0,
            "avg_verify_time_ms": mean(r.verify_time_ms for r in self.records) if self.records else 0.0,
            "communication_overhead_messages": self.messages_sent,
            "malicious_rejected": self.malicious_rejected,
            "malicious_accepted": self.malicious_accepted,
            "by_domain": by_domain,
        }

    def export_json(self, path: Path) -> None:
        payload = {
            "summary": self.summary(),
            "records": [asdict(r) for r in self.records],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def export_csv(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(asdict(VerificationRecord("", "", False, False, 0, 0, 0, 0)).keys())
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for record in self.records:
                writer.writerow(asdict(record))
