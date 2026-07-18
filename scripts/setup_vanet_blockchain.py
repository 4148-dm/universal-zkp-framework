"""
Compile and trusted-setup for VANET + Blockchain circuits only.

Does NOT touch identity_verification or root-level IoT artifacts.
Requires snarkjs_proofs/pot12_final.ptau (run npm run setup:prepare once).
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def run(cmd: str, cwd: Path) -> None:
    print(f"[RUN] {cmd}")
    result = subprocess.run(cmd, cwd=cwd, shell=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"Failed: {cmd}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Setup trust + transaction circuits.")
    parser.add_argument("--compile-only", action="store_true")
    parser.add_argument("--setup-only", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    pot = root / "snarkjs_proofs" / "pot12_final.ptau"
    if not args.compile_only and not pot.exists():
        print("Missing pot12_final.ptau — run once:")
        print("  npm run setup:powersoftau && npm run setup:contribute && npm run setup:prepare")
        raise SystemExit(1)

    for sub in ("trust", "transaction"):
        (root / "snarkjs_proofs" / sub).mkdir(parents=True, exist_ok=True)

    if not args.setup_only:
        run("npm run compile:trust", root)
        run("npm run compile:transaction", root)

    if not args.compile_only:
        run("npm run setup:trust", root)
        run("npm run setup:transaction", root)
        run("npm run zkey:contribute:trust", root)
        run("npm run zkey:contribute:transaction", root)
        run("npm run vkey:trust", root)
        run("npm run vkey:transaction", root)

    print("[OK] VANET + Blockchain circuits ready under snarkjs_proofs/trust and snarkjs_proofs/transaction")


if __name__ == "__main__":
    main()
