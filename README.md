# Universal Zero-Knowledge Proof Framework for Blockchain, IoT, and VANET Systems using zkSNARKs

This repository provides a research-grade prototype that combines:

- A Python event-driven simulation layer
- Real Circom circuits
- Real `snarkjs` witness/proof/verification workflow
- A universal verification abstraction shared across three domains:
  - Blockchain transaction validation
  - IoT device authentication
  - VANET trust verification

## 1) System Architecture

### Layer A: Simulation Layer (Python)
- Node/domain behavior simulation
- Event-driven message exchange and latency injection
- Malicious/failure scenario injection
- Metrics logging (latency, success rate, communication overhead)

### Layer B: ZKP Layer (Circom + snarkjs)
- Circuit definitions under `circom_circuits/`
- Witness generation through generated WASM + `generate_witness.js`
- Proof generation and verification with Groth16 (`snarkjs`)

### Layer C: Universal Verification Engine
- `zkp_engine/interface.py` defines a common interface
- `zkp_engine/snarkjs_backend.py` implements shared `generate_and_verify()`

### Layer D: Domain Modules
- `blockchain_module/module.py`
- `iot_module/module.py`
- `vanet_module/module.py`

Each domain uses domain-specific payload logic but delegates proof lifecycle to the same ZKP backend.

## 2) Project Structure

```text
universal-zkp-framework/
├── python_simulation/
│   ├── core/
│   └── main.py
├── circom_circuits/
├── snarkjs_proofs/
├── zkp_engine/
├── blockchain_module/
├── iot_module/
├── vanet_module/
├── logs/
├── docs/
├── requirements.txt
└── package.json
```

## 3) Dependency Installation (Mandatory)

### Python dependencies
```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Node.js dependencies (`snarkjs`)
```bash
npm install
```

### Circom compiler setup
Install Circom 2.x and confirm:
```bash
circom --version
```

If `circom` is not available, install from the official Circom releases/build instructions and ensure it is in your PATH.

## 4) Circuit Compilation

```bash
mkdir -p snarkjs_proofs/identity snarkjs_proofs/transaction snarkjs_proofs/trust
npm run compile:identity
npm run compile:transaction
npm run compile:trust
```

## 5) Trusted Setup (Powers of Tau + Groth16)

```bash
npm run setup:powersoftau
npm run setup:contribute
npm run setup:prepare

npm run setup:identity
npm run setup:transaction
npm run setup:trust

npm run zkey:contribute:identity
npm run zkey:contribute:transaction
npm run zkey:contribute:trust

npm run vkey:identity
npm run vkey:transaction
npm run vkey:trust
```

Script-based alternative:
```bash
python scripts/zkp_pipeline.py --phase all
```

## 6) Proof Generation

The Python backend writes input JSON to per-circuit folders and runs:

1. Witness generation (`node generate_witness.js ...`)
2. Proof generation (`snarkjs groth16 prove ...`)

Manual example (identity circuit):
```bash
node snarkjs_proofs/identity/identity_verification_js/generate_witness.js snarkjs_proofs/identity/identity_verification_js/identity_verification.wasm snarkjs_proofs/identity/input.json snarkjs_proofs/identity/witness.wtns
npx snarkjs groth16 prove snarkjs_proofs/identity/identity_verification_final.zkey snarkjs_proofs/identity/witness.wtns snarkjs_proofs/identity/proof.json snarkjs_proofs/identity/public.json
```

## 7) Proof Verification

Manual example:
```bash
npx snarkjs groth16 verify snarkjs_proofs/identity/verification_key.json snarkjs_proofs/identity/public.json snarkjs_proofs/identity/proof.json
```

Equivalent verification flow is called from `zkp_engine/snarkjs_backend.py`.

### Optional Solidity verifier export
```bash
npx snarkjs zkey export solidityverifier snarkjs_proofs/identity/identity_verification_final.zkey contracts/IdentityVerifier.sol
```

## 8) Running the Python Simulation

```bash
python -m python_simulation.main
python -m python_simulation.main --rounds 30 --nodes-per-domain 50
python -m python_simulation.main --scalability --rounds 20
```

Outputs:
- `logs/simulation.log`
- `logs/metrics_summary.json`
- `logs/scalability_results.json` (when `--scalability` is used)

The default scenario executes mixed rounds across blockchain, IoT, and VANET with malicious perturbations in ~20% of rounds.

## 9) End-to-End Workflow (Input → ZKP → Verification → Metrics)

1. Domain module creates a payload (`blockchain_module`, `iot_module`, or `vanet_module`).
2. Universal backend receives `(circuit_name, payload)`.
3. Witness is generated from circuit WASM.
4. Proof is generated via Groth16.
5. Verification is executed using exported verification key.
6. Simulation layer records latency/success and network overhead.
7. Aggregated metrics are written to JSON logs.

## 10) Research Discussion

### Scalability Analysis
- Verification runtime increases with circuit complexity and witness size.
- Communication overhead scales with message volume and node count.
- The architecture can scale horizontally by parallel simulation workers and batched proof verification.

### Security Analysis
- Zero-knowledge flow demonstrates statement validity without revealing private inputs.
- Malicious scenario injection tests rejection behavior when commitments/public outputs are tampered.
- Separation of simulation and proof backends limits cross-layer trust assumptions.

### Interoperability Discussion
- Shared backend interface enables circuit/backend substitution (e.g., PLONK backend extension).
- Domain modules remain independent from cryptographic command plumbing.
- Optional Solidity verifier integration can consume generated verification keys and proof artifacts.

### Limitations
- Prototype circuits use compact arithmetic relations to keep reproducibility straightforward.
- Network model is latency-based and not yet radio-physics or consensus-protocol complete.
- Trusted setup here is local and demonstrative; production requires stronger ceremony discipline.

### Future Improvements
- Integrate Poseidon/MiMC hash gadgets and signature verification gadgets.
- Add asyncio-based high-concurrency simulation and adversarial network models.
- Add Solidity verifier contracts and on-chain gas benchmarking.
- Add parameter sweeps and automated plotting for thesis experiments.

---

## 11) Multi-Domain Simulation Extension

A full Python simulation layer is integrated without modifying your working identity pipeline at the repository root.

**New modules:** `python_simulation/controller.py`, `iot_module/iot_node.py`, `vanet_module/vehicle_node.py`, `blockchain_module/node.py`, `zkp_engine/zkp_wrapper.py`

**Run:**
```bash
python -m python_simulation.main --rounds 3 --iot-nodes 3 --vanet-nodes 0 --blockchain-nodes 0
```

See [docs/SIMULATION_GUIDE.md](docs/SIMULATION_GUIDE.md) for architecture, CLI options, metrics exports, and plots.

**VANET + Blockchain circuits:** [docs/VANET_BLOCKCHAIN_SETUP.md](docs/VANET_BLOCKCHAIN_SETUP.md) — compile/setup with `python scripts/setup_vanet_blockchain.py`, then `--vanet-only` / `--blockchain-only` / full simulation.
