"""
Blockchain domain facade.
"""

from __future__ import annotations

from typing import Any, Dict

from blockchain_module.circuit_io import build_transaction_input
from blockchain_module.ledger import DistributedLedger
from blockchain_module.node import BlockchainNode
from zkp_engine.interface import UniversalZKPEngine


class BlockchainModule:
    circuit_name = "transaction_validation"

    def __init__(self, engine: UniversalZKPEngine) -> None:
        self.engine = engine

    def create_transaction_payload(self, sender_balance: int, amount: int, fee: int) -> Dict[str, Any]:
        return build_transaction_input(sender_balance, amount, fee)

    def verify_transaction(self, payload: Dict[str, Any], **kwargs):
        return self.engine.generate_and_verify(
            self.circuit_name,
            payload,
            domain="blockchain",
            **kwargs,
        )

    def spawn_nodes(self, count: int, malicious_ratio: float = 0.0) -> list[BlockchainNode]:
        import random

        return [
            BlockchainNode(
                node_id=f"bc_{index:03d}",
                engine=self.engine,
                balance=random.randint(500, 2000),
                is_malicious=random.random() < malicious_ratio,
            )
            for index in range(count)
        ]


__all__ = ["BlockchainModule", "BlockchainNode", "DistributedLedger", "Block", "Transaction"]
