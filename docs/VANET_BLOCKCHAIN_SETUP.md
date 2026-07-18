# VANET & Blockchain ZKP Setup

IoT (`identity_verification` at project root) is **unchanged**. This guide covers the two new Groth16 circuits.

## Circuits

| Circuit | File | Public signals |
|---------|------|----------------|
| VANET | `circom_circuits/trust_verification.circom` | `identity_commitment`, `mobility_commitment`, `valid` |
| Blockchain | `circom_circuits/transaction_validation.circom` | `state_commitment`, `valid` |

### VANET constraints
1. `identity_commitment = vehicle_private_id² + nonce`
2. `mobility_commitment = pos_x + pos_y·10000 + speed·1000000`
3. `valid = 1` when constraints hold

### Blockchain constraints
1. `sender_balance_after = sender_balance_before - transfer_amount - fee`
2. `state_commitment` binds the transition
3. `valid = 1` when constraints hold

## One-time compile + trusted setup

```bash
cd universal-zkp-framework
npm install

# Powers of Tau (once per project, if not done)
npm run setup:powersoftau
npm run setup:contribute
npm run setup:prepare

# VANET + Blockchain only (does not touch IoT)
python scripts/setup_vanet_blockchain.py
```

Artifacts:
- `snarkjs_proofs/trust/trust_verification_js/`
- `snarkjs_proofs/trust/trust_verification_final.zkey`
- `snarkjs_proofs/trust/verification_key.json`
- `snarkjs_proofs/transaction/...` (same pattern)

Simulation proofs are written to `snarkjs_proofs/<domain>/simulation_runs/` — never the repo root.

## Simulation commands

```bash
# IoT only (existing root pipeline — unchanged)
python -m python_simulation.main --iot-only --rounds 2 --iot-nodes 3

# VANET only
python -m python_simulation.main --vanet-only --rounds 2 --vanet-nodes 4

# Blockchain only
python -m python_simulation.main --blockchain-only --rounds 2 --blockchain-nodes 4

# All three domains
python -m python_simulation.main --rounds 3 --iot-nodes 2 --vanet-nodes 2 --blockchain-nodes 2
```

Logs: `logs/metrics_summary.json`, `logs/metrics_detailed.json`, `logs/metrics_records.csv`

## Manual proof test (VANET)

```bash
# Example input (matches vanet_module/circuit_io.py)
python -c "import json; from vanet_module.circuit_io import build_trust_input; print(json.dumps(build_trust_input(42,7,100,200,60)))" > snarkjs_proofs/trust/input.json

node snarkjs_proofs/trust/trust_verification_js/generate_witness.js \
  snarkjs_proofs/trust/trust_verification_js/trust_verification.wasm \
  snarkjs_proofs/trust/input.json snarkjs_proofs/trust/witness.wtns

npx snarkjs groth16 prove snarkjs_proofs/trust/trust_verification_final.zkey \
  snarkjs_proofs/trust/witness.wtns snarkjs_proofs/trust/proof.json snarkjs_proofs/trust/public.json

npx snarkjs groth16 verify snarkjs_proofs/trust/verification_key.json \
  snarkjs_proofs/trust/public.json snarkjs_proofs/trust/proof.json
```

Compute commitments in Python:

```python
from vanet_module.circuit_io import build_trust_input
print(build_trust_input(42, 7, 100, 200, 60))
```
