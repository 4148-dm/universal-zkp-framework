
from __future__ import annotations

from typing import Any, Dict


def build_transaction_input(
    sender_balance_before: int,
    transfer_amount: int,
    fee: int,
    *,
    tamper_commitment: bool = False,
) -> Dict[str, Any]:

    honest_after = sender_balance_before - transfer_amount - fee

    if tamper_commitment:
        # malicious node tries to fake remaining balance
        after = sender_balance_before
    else:
        after = honest_after

    return {
        "sender_balance_before": sender_balance_before,
        "transfer_amount": transfer_amount,
        "fee": fee,
        "sender_balance_after": after,
    }
