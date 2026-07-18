from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def run(cmd: str, cwd: Path) -> None:
    print(f"[RUN] {cmd}")
    result = subprocess.run(cmd, cwd=cwd, shell=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"Command failed: {cmd}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Circom + snarkjs setup pipeline.")
    parser.add_argument("--phase", choices=["compile", "setup", "all"], default="all")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    run("npm install", root)
    run("mkdir -p snarkjs_proofs/identity snarkjs_proofs/transaction snarkjs_proofs/trust", root)

    if args.phase in {"compile", "all"}:
        run("npm run compile:identity", root)
        run("npm run compile:transaction", root)
        run("npm run compile:trust", root)

    if args.phase in {"setup", "all"}:
        run("npm run setup:powersoftau", root)
        run("npm run setup:contribute", root)
        run("npm run setup:prepare", root)
        run("npm run setup:identity", root)
        run("npm run setup:transaction", root)
        run("npm run setup:trust", root)
        run("npm run zkey:contribute:identity", root)
        run("npm run zkey:contribute:transaction", root)
        run("npm run zkey:contribute:trust", root)
        run("npm run vkey:identity", root)
        run("npm run vkey:transaction", root)
        run("npm run vkey:trust", root)

    print("[OK] Pipeline completed.")


if __name__ == "__main__":
    main()
