"""
Configurable node spawning for multi-domain ZKP simulation.
"""

from __future__ import annotations

from dataclasses import dataclass

from blockchain_module.module import BlockchainModule
from iot_module.module import IoTModule
from vanet_module.module import VANETModule
from zkp_engine.interface import UniversalZKPEngine


@dataclass
class SimulationFleet:
    iot_nodes: list
    vehicles: list
    blockchain_nodes: list


class NodeSpawner:
    def __init__(self, engine: UniversalZKPEngine) -> None:
        self.iot = IoTModule(engine)
        self.vanet = VANETModule(engine)
        self.blockchain = BlockchainModule(engine)

    def spawn(
        self,
        iot_count: int,
        vanet_count: int,
        blockchain_count: int,
        malicious_ratio: float,
    ) -> SimulationFleet:
        return SimulationFleet(
            iot_nodes=self.iot.spawn_nodes(iot_count, malicious_ratio) if iot_count else [],
            vehicles=self.vanet.spawn_vehicles(vanet_count, malicious_ratio) if vanet_count else [],
            blockchain_nodes=self.blockchain.spawn_nodes(blockchain_count, malicious_ratio)
            if blockchain_count
            else [],
        )

    def available_domains(self, engine: UniversalZKPEngine) -> dict[str, bool]:
        return {
            "iot": engine.is_circuit_ready("identity_verification"),
            "vanet": engine.is_circuit_ready("trust_verification"),
            "blockchain": engine.is_circuit_ready("transaction_validation"),
        }
