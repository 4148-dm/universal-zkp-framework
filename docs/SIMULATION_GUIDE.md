# Multi-Domain ZKP Simulation Guide

This extension integrates IoT, VANET, and blockchain **simulations** with your **existing** Circom + snarkjs Groth16 pipeline. Nothing in `circom_circuits/identity_verification.circom` or root-level identity artifacts is modified.

## Architecture (Extended)

```text
python_simulation/          Master controller, spawner, plots
├── controller.py           Orchestrates all domains per round
├── spawner.py              Configurable node counts
├── visualization.py        Matplotlib exports
└── main.py                 CLI entry point

zkp_engine/
├── zkp_wrapper.py          compile_circuit, generate_witness, generate_proof, verify_proof
├── circuit_paths.py        Auto-detects root identity + snarkjs_proofs/* layouts
├── snarkjs_backend.py      Domain-facing engine (uses per-run output dirs)
└── interface.py            ProofResult with split timing metrics

iot_module/                 IoTNode + IoTVerifierServer
vanet_module/               VehicleNode + RoadsideVerifier
blockchain_module/          BlockchainNode + Block + DistributedLedger
```

## How Domains Use the ZKP Engine

| Domain | Node class | Circuit | Research claim proved |
|--------|------------|---------|------------------------|
| IoT | `IoTNode` | `identity_verification` (root) | Device knows secret ID without revealing it |
| VANET | `VehicleNode` | `trust_verification` | Trust score matches mobility/behavior |
| Blockchain | `BlockchainNode` | `transaction_validation` | Balance transition + commitment valid |

**IoT** uses your working root pipeline (`identity_verification_js/`, `verification_key.json`).

**VANET** and **Blockchain** run only when their circuits are compiled and keys exist under `snarkjs_proofs/transaction` and `snarkjs_proofs/trust`. The controller logs a skip warning otherwise — your identity setup is never overwritten (proofs go to `simulation_runs/` subfolders).

## Prerequisites

1. Working identity pipeline (already done):
   - `identity_verification_js/`
   - `verification_key.json`
   - `*.zkey` at project root or in `snarkjs_proofs/identity/`

2. Python environment:
   ```bash
   pip install -r requirements.txt
   ```

3. Optional domains (compile + trusted setup via existing `package.json` scripts):
   ```bash
   npm run compile:transaction
   npm run setup:transaction
   # ... contribute + vkey scripts
   ```

## Run Simulation

From project root:

```bash
# IoT-focused demo (identity circuit only)
python -m python_simulation.main --rounds 2 --iot-nodes 2 --vanet-nodes 0 --blockchain-nodes 0

# Full multi-domain (requires all circuits ready)
python -m python_simulation.main --rounds 3 --iot-nodes 3 --vanet-nodes 3 --blockchain-nodes 3 --malicious-ratio 0.2

# Scalability sweep + plot
python -m python_simulation.main --scalability --rounds 2
```

## Outputs

| File | Description |
|------|-------------|
| `logs/simulation.log` | Event trace |
| `logs/metrics_summary.json` | Aggregated stats |
| `logs/metrics_detailed.json` | Per-verification JSON |
| `logs/metrics_records.csv` | CSV for thesis tables |
| `logs/plots/*.png` | Latency / scalability charts |
| `simulation_runs/<run>_<node>/` | Per-node proof artifacts (does not touch root `proof.json`) |

## Direct ZKP Wrapper Usage (Python API)

```python
from pathlib import Path
from zkp_engine import resolve_circuit, generate_witness, generate_proof, verify_proof

root = Path(".")
paths = resolve_circuit(root, "identity_verification")
out = paths.simulation_output_dir("manual_test")
payload = {"private_id": 5, "nonce": 3, "identity_commitment": 28}
wtns, w_ms = generate_witness(paths, payload, out)
proof, public, p_ms = generate_proof(paths, wtns, out)
ok, v_ms, msg = verify_proof(paths, proof, public)
```

## Malicious Node Behavior

- **IoT**: tampered `identity_commitment` → proof fails at verifier (unchanged)
- **VANET**: tampered `identity_commitment` or `mobility_commitment` → Groth16 rejection; RSU checks `valid==1` in `public.json`
- **Blockchain**: tampered `state_commitment` → proof fails; block rejected if any tx `valid!=1`

See [VANET_BLOCKCHAIN_SETUP.md](VANET_BLOCKCHAIN_SETUP.md) for compile/setup and domain-only CLI flags (`--iot-only`, `--vanet-only`, `--blockchain-only`).

Metrics track `malicious_rejected` vs `malicious_accepted`.

## Thesis Notes

- Simulation models network latency, not RF propagation or real consensus.
- ZKP operations invoke real `snarkjs` — not if-else fake crypto.
- Scalability experiments vary node counts and export comparative plots.
