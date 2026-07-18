"""
Lightweight in-memory ledger for proof-backed block acceptance simulation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from blockchain_module.block import Block


@dataclass
class DistributedLedger:
    chain: List[Block] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.chain:
            genesis = Block(index=0, previous_hash="0" * 64, transactions=[])
            self.chain.append(genesis)

    @property
    def tip(self) -> Block:
        return self.chain[-1]

    def accept_block(self, block: Block, all_tx_verified: bool) -> bool:
        if not all_tx_verified:
            return False
        expected_prev = self.tip.block_hash()
        if block.previous_hash != expected_prev:
            return False
        block.index = len(self.chain)
        self.chain.append(block)
        return True
