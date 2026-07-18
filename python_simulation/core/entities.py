from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class NetworkNode:
    node_id: str
    domain: str
    is_malicious: bool = False
    state: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Message:
    src: str
    dst: str
    payload: Dict[str, Any]
    timestamp_ms: float
