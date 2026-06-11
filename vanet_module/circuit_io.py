"""
VANET circuit input helpers — must match circom_circuits/trust_verification.circom.
"""

from __future__ import annotations

from typing import Any, Dict

MOBILITY_Y_SCALE = 10_000
MOBILITY_SPEED_SCALE = 1_000_000


def identity_commitment(vehicle_private_id: int, nonce: int) -> int:
    return vehicle_private_id * vehicle_private_id + nonce


def mobility_commitment(pos_x: int, pos_y: int, speed: int) -> int:
    return pos_x + pos_y * MOBILITY_Y_SCALE + speed * MOBILITY_SPEED_SCALE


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
    "identity_commitment": int(id_commit),
    "mobility_commitment": int(mob_commit),
    }
