"""
Proof-backed block structure for simulated distributed ledger research.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class Transaction:
    tx_id: str
    sender: str
    receiver: str
    amount: int
    fee: int
    zkp_verified: bool
    proof_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Block:
    index: int
    previous_hash: str
    transactions: List[Transaction]
    timestamp_ms: float = field(default_factory=lambda: time.time() * 1000)
    nonce: int = 0

    def block_hash(self) -> str:
        payload = {
            "index": self.index,
            "previous_hash": self.previous_hash,
            "timestamp_ms": self.timestamp_ms,
            "transactions": [
                {
                    "tx_id": tx.tx_id,
                    "sender": tx.sender,
                    "receiver": tx.receiver,
                    "amount": tx.amount,
                    "fee": tx.fee,
                    "zkp_verified": tx.zkp_verified,
                }
                for tx in self.transactions
            ],
            "nonce": self.nonce,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
