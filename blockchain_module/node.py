"""
Blockchain node creating proof-backed transactions and propagating blocks.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from blockchain_module.block import Block, Transaction
from blockchain_module.circuit_io import build_transaction_input
from zkp_engine.interface import ProofResult, UniversalZKPEngine
from zkp_engine.public_signals import read_public_signals


@dataclass
class BlockchainNode:
    """
    Simulated validator/miner node. Each transaction is accepted only if its
    ZKP validates balance transition constraints and public valid signal == 1.
    """

    node_id: str
    engine: UniversalZKPEngine
    balance: int = 1000
    is_malicious: bool = False
    circuit_name: str = "transaction_validation"
    mempool: list[Transaction] = field(default_factory=list)

    def build_transaction_payload(self, amount: int, fee: int) -> Dict[str, Any]:
        return build_transaction_input(
            self.balance,
            amount,
            fee,
            tamper_commitment=self.is_malicious,
        )

    def create_proof_backed_transaction(
        self,
        receiver: str,
        run_id: str,
    ) -> Tuple[Transaction, ProofResult]:
        amount = random.randint(1, min(50, max(1, self.balance // 4)))
        fee = 1
        payload = self.build_transaction_payload(amount, fee)
        result = self.engine.generate_and_verify(
            self.circuit_name,
            payload,
            run_id=run_id,
            domain="blockchain",
            node_id=self.node_id,
        )
        result.malicious = self.is_malicious

        valid_signal = read_public_signals(result.public_path)
        zkp_ok = result.success and valid_signal == 1

        tx = Transaction(
            tx_id=str(uuid.uuid4())[:8],
            sender=self.node_id,
            receiver=receiver,
            amount=amount,
            fee=fee,
            zkp_verified=zkp_ok,
            proof_metadata={
                "witness_time_ms": result.witness_time_ms,
                "prove_time_ms": result.prove_time_ms,
                "verify_time_ms": result.verify_time_ms,
                "valid_signal": valid_signal,
                "state_commitment": payload["state_commitment"],
            },
        )
        if zkp_ok and not self.is_malicious:
            self.balance -= amount + fee
        self.mempool.append(tx)
        return tx, result

    def mine_block(self, previous_hash: str) -> Block:
        verified = [tx for tx in self.mempool if tx.zkp_verified]
        block = Block(index=-1, previous_hash=previous_hash, transactions=verified)
        self.mempool = [tx for tx in self.mempool if not tx.zkp_verified]
        return block
