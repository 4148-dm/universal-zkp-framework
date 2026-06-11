"""
Blockchain circuit input helpers — must match circom_circuits/transaction_validation.circom.
"""

from __future__ import annotations

from typing import Any, Dict


def state_commitment(
    sender_balance_before: int,
    transfer_amount: int,
    fee: int,
    sender_balance_after: int,
) -> int:
    return (
        sender_balance_before
        + transfer_amount * 7
        + fee * 13
        + sender_balance_after * 17
    )


def build_transaction_input(
    sender_balance_before: int,
    transfer_amount: int,
    fee: int,
    *,
    tamper_commitment: bool = False,
) -> Dict[str, Any]:
    """Build snarkjs input.json payload for transaction_validation."""
    after = sender_balance_before - transfer_amount - fee
    commitment = state_commitment(sender_balance_before, transfer_amount, fee, after)
    if tamper_commitment:
        commitment += 3
    return {
        "sender_balance_before": sender_balance_before,
        "transfer_amount": transfer_amount,
        "fee": fee,
        "sender_balance_after": after,
        "state_commitment": commitment,
    }
