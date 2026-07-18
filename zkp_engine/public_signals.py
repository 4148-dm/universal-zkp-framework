"""Read Groth16 public signals exported by snarkjs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List


def read_public_signals(public_path: Path | None) -> List[str]:
    if public_path is None or not public_path.exists():
        return []

    try:
        data = json.loads(public_path.read_text(encoding="utf-8"))
    except Exception:
        return []

    if not isinstance(data, list):
        return []

    return [str(x) for x in data]


