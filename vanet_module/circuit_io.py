from __future__ import annotations
from pathlib import Path
from typing import Any, Dict

"""
VANET circuit input helpers — must match circom_circuits/trust_verification.circom.
"""


import json
import subprocess
MOBILITY_Y_SCALE = 10_000
MOBILITY_SPEED_SCALE = 1_000_000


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


def identity_commitment(vehicle_private_id: int, nonce: int) -> int:
    return poseidon_hash(
        [
            vehicle_private_id,
            nonce,
        ]
    )
def mobility_commitment(pos_x: int, pos_y: int, speed: int) -> int:
    return poseidon_hash(
        [
            pos_x,
            pos_y,
            speed,
        ]
    )
def build_trust_input(
    vehicle_private_id: int,
    nonce: int,
    pos_x: int,
    pos_y: int,
    speed: int,
    *,
    tamper_identity: bool = False,
    tamper_mobility: bool = False,
) -> Dict[str, Any]:
    """Build snarkjs input.json payload for trust_verification."""
    id_commit = identity_commitment(vehicle_private_id, nonce)
    mob_commit = mobility_commitment(pos_x, pos_y, speed)
    if tamper_identity:
        id_commit += 1
    if tamper_mobility:
        mob_commit += 1
    return {
    "vehicle_private_id": int(vehicle_private_id),
    "nonce": int(nonce),
    "pos_x": int(pos_x),
    "pos_y": int(pos_y),
    "speed": int(speed),
    "identity_commitment": str(id_commit),
    "mobility_commitment": str(mob_commit),
    }
