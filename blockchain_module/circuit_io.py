
from __future__ import annotations

import json
import subprocess
from typing import Any, Dict


def poseidon_hash(inputs: list[int]) -> int:
    result = subprocess.run(
        [
            "node",
            "zkp_engine/poseidon_helper.js",
            json.dumps(inputs),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip())


def state_commitment(
    sender_balance_before: int,
    transfer_amount: int,
    fee: int,
    sender_balance_after: int,
) -> int:
    return poseidon_hash(
        [
            sender_balance_before,
            transfer_amount,
            fee,
            sender_balance_after,
        ]
    )


def build_transaction_input(
    sender_balance_before: int,
    transfer_amount: int,
    fee: int,
    *,
    tamper_commitment: bool = False,
) -> Dict[str, Any]:
    honest_after = sender_balance_before - transfer_amount - fee
    if tamper_commitment:
        # malicious node tries to fake remaining balance -- this still violates
        # the circuit's arithmetic constraint (before - transfer - fee === after),
        # independent of the commitment check.
        after = sender_balance_before
    else:
        after = honest_after

    # state_commitment is always computed honestly from whatever "after" value
    # is being submitted (matching VANET's pattern) -- the tampered case is
    # still rejected via the arithmetic constraint above, same behavior as before.
    commit = state_commitment(sender_balance_before, transfer_amount, fee, after)

    return {
        "sender_balance_before": int(sender_balance_before),
        "transfer_amount": int(transfer_amount),
        "fee": int(fee),
        "sender_balance_after": int(after),
        "state_commitment": str(commit),
    }
