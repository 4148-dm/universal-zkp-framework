"""
Reusable Groth16 wrapper around the existing Circom + snarkjs CLI workflow.

Each function invokes the same commands used in manual proof generation; no
cryptographic logic is reimplemented in Python.
"""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any

from zkp_engine.circuit_paths import CircuitPaths, resolve_circuit
from zkp_engine.resource_profiler import run_with_profiling

class ZKPWrapperError(RuntimeError):
    pass

def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        cmd,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
    )

    print("\n==============================")
    print("COMMAND:")
    print(" ".join(cmd))
    print("==============================")

    if result.stdout:
        print("STDOUT:")
        print(result.stdout)

    if result.stderr:
        print("STDERR:")
        print(result.stderr)

    return result


def compile_circuit(
    project_root: Path,
    circuit_name: str,
    output_subdir: str | None = None,
) -> CircuitPaths:
    """
    Compile a .circom file with the Circom CLI.

    By default, identity_verification is left at the project root layout; other
    circuits compile into snarkjs_proofs/<subdir>.
    """
    paths = resolve_circuit(project_root, circuit_name)
    circom_file = project_root / "circom_circuits" / f"{circuit_name}.circom"
    if not circom_file.exists():
        raise ZKPWrapperError(f"Missing circuit source: {circom_file}")

    if circuit_name == "identity_verification" and paths is not None:
        return paths

    out_dir = project_root / "snarkjs_proofs" / (output_subdir or _default_subdir(circuit_name))
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "circom",
        str(circom_file),
        "--r1cs",
        "--wasm",
        "--sym",
        "-o",
        str(out_dir),
    ]
    result = _run(cmd, project_root)
    if result.returncode != 0:
        raise ZKPWrapperError(result.stderr or result.stdout or "circom compile failed")

    resolved = resolve_circuit(project_root, circuit_name)
    if resolved is None:
        raise ZKPWrapperError(
            f"Compile finished but artifacts for '{circuit_name}' could not be resolved."
        )
    return resolved


FIELD_ELEMENT_KEYS = {"identity_commitment", "mobility_commitment", "state_commitment"}

def sanitize_input(payload: dict) -> dict:
    clean = {}
    for k, v in payload.items():
        if k in FIELD_ELEMENT_KEYS:
            clean[k] = str(v)
        elif isinstance(v, bool):
            clean[k] = int(v)
        elif isinstance(v, float):
            clean[k] = int(round(v))
        elif v is None:
            raise Exception(f"Null value in ZKP input: {k}")
        else:
            clean[k] = int(v)
    return clean

def generate_witness(
    paths: CircuitPaths,
    input_payload: dict[str, Any],
    output_dir: Path,
) -> tuple[Path, float]:
    """Generate witness.wtns from circuit input JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    input_payload = sanitize_input(input_payload)
    print("ZKP INPUT DEBUG:", input_payload)
    print("========== ZKP INPUT ==========")
    print(json.dumps(input_payload, indent=2))
    print("===============================")
    input_path = output_dir / "input.json"
    witness_path = output_dir / "witness.wtns"
    input_path.write_text(
        json.dumps(input_payload, indent=2),
        encoding="utf-8"
    )
    print("Written input.json:")
    print(input_path.read_text())
    start = time.perf_counter()
    print("WASM USED:", paths.wasm_path)
    print("ZKEY USED:", paths.zkey_path)
    print("R1CS DIR:", paths.base_dir)
    cmd = [
            "node",
            str(paths.witness_generator),
            str(paths.wasm_path),
            str(input_path),
            str(witness_path),
        ]
    result, resource_profile = run_with_profiling(cmd, paths.base_dir)
    print("\n==============================")
    print("COMMAND:")
    print(" ".join(cmd))
    print("==============================")
    if result.stdout:
        print("STDOUT:")
        print(result.stdout)
    if result.stderr:
        print("STDERR:")
        print(result.stderr)
    print("RESOURCE PROFILE (witness generation):")
    print(json.dumps(resource_profile, indent=2))
    elapsed_ms = (time.perf_counter() - start) * 1000
    if result.returncode != 0 or not witness_path.exists():
        raise ZKPWrapperError(result.stderr or "witness generation failed")
    return witness_path, elapsed_ms, resource_profile


def generate_proof(
    paths: CircuitPaths,
    witness_path: Path,
    output_dir: Path,
) -> tuple[Path, Path, float]:
    """Run snarkjs groth16 prove."""
    output_dir.mkdir(parents=True, exist_ok=True)
    proof_path = output_dir / "proof.json"
    public_path = output_dir / "public.json"

    start = time.perf_counter()
    cmd = [
        "npx",
        "snarkjs",
        "groth16",
        "prove",
        str(paths.zkey_path),
        str(witness_path),
        str(proof_path),
        str(public_path),
    ]
    result = _run(cmd, paths.base_dir)
    elapsed_ms = (time.perf_counter() - start) * 1000
    if result.returncode != 0 or not proof_path.exists():
        raise ZKPWrapperError(result.stderr)
    return proof_path, public_path, elapsed_ms


def verify_proof(
    paths: CircuitPaths,
    proof_path: Path,
    public_path: Path,
) -> tuple[bool, float, str]:
    """Run snarkjs groth16 verify."""
    start = time.perf_counter()
    cmd = [
        "npx",
        "snarkjs",
        "groth16",
        "verify",
        str(paths.verification_key),
        str(public_path),
        str(proof_path),
    ]
    result = _run(cmd, paths.base_dir)
    elapsed_ms = (time.perf_counter() - start) * 1000
    ok = result.returncode == 0
    message = (result.stdout or result.stderr or "").strip()
    return ok, elapsed_ms, message


def _default_subdir(circuit_name: str) -> str:
    return {
        "identity_verification": "identity",
        "transaction_validation": "transaction",
        "trust_verification": "trust",
    }.get(circuit_name, circuit_name)
