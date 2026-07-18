"""
Resolves Circom/snarkjs artifact locations without modifying the user's working setup.

The identity_verification pipeline is detected at the project root when present
(identity_verification_js/, verification_key.json). Additional circuits use
snarkjs_proofs/<circuit_name>/ when compiled there.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class CircuitPaths:
    """Filesystem locations for one compiled Groth16 circuit."""

    name: str
    base_dir: Path
    wasm_path: Path
    witness_generator: Path
    r1cs_path: Path
    zkey_path: Path
    verification_key: Path
    circom_source: Path

    def simulation_output_dir(self, run_id: str) -> Path:
        """Per-run folder so root-level proof artifacts are not overwritten."""
        out = self.base_dir / "simulation_runs" / run_id
        out.mkdir(parents=True, exist_ok=True)
        return out


def _find_zkey(directory: Path, stem: str) -> Optional[Path]:
    candidates = [
        directory / f"{stem}_final.zkey",
        directory / f"{stem}_0001.zkey",
        directory / "circuit_final.zkey",
        directory / "final.zkey",
    ]
    for path in candidates:
        if path.exists():
            return path
    zkeys = sorted(directory.glob("*.zkey"))
    return zkeys[0] if zkeys else None


def resolve_circuit(project_root: Path, circuit_name: str) -> Optional[CircuitPaths]:
    """
    Return resolved paths for a circuit, or None if required artifacts are missing.
    """
    circom_source = project_root / "circom_circuits" / f"{circuit_name}.circom"
    if not circom_source.exists():
        return None

    # User's working identity pipeline lives at repository root.
#    if circuit_name == "identity_verification":
#        root_js = project_root / "identity_verification_js"
#        if root_js.exists():
#            wasm = root_js / "identity_verification.wasm"
#            witness_gen = root_js / "generate_witness.js"
#            zkey = _find_zkey(project_root, "identity_verification")
#            vkey = project_root / "verification_key.json"
#            r1cs = project_root / "identity_verification.r1cs"
#            if wasm.exists() and witness_gen.exists() and zkey and vkey.exists():
#                return CircuitPaths(
#                    name=circuit_name,
#                    base_dir=project_root,
#                    wasm_path=wasm,
#                    witness_generator=witness_gen,
#                    r1cs_path=r1cs,
#                    zkey_path=zkey,
#                    verification_key=vkey,
#                    circom_source=circom_source,
#                )

    subdir = project_root / "snarkjs_proofs" / _circuit_folder(circuit_name)
    js_dir = subdir / f"{circuit_name}_js"
    if js_dir.exists():
        wasm = js_dir / f"{circuit_name}.wasm"
        witness_gen = js_dir / "generate_witness.js"
        zkey = _find_zkey(subdir, circuit_name)
        vkey = subdir / "verification_key.json"
        r1cs = subdir / f"{circuit_name}.r1cs"
        if wasm.exists() and witness_gen.exists() and zkey and vkey.exists():
            return CircuitPaths(
                name=circuit_name,
                base_dir=subdir,
                wasm_path=wasm,
                witness_generator=witness_gen,
                r1cs_path=r1cs,
                zkey_path=zkey,
                verification_key=vkey,
                circom_source=circom_source,
            )

    return None


def _circuit_folder(circuit_name: str) -> str:
    mapping = {
        "identity_verification": "identity",
        "transaction_validation": "transaction",
        "trust_verification": "trust",
    }
    return mapping.get(circuit_name, circuit_name)


def list_available_circuits(project_root: Path) -> list[str]:
    names = []
    for path in (project_root / "circom_circuits").glob("*.circom"):
        if resolve_circuit(project_root, path.stem):
            names.append(path.stem)
    return names
