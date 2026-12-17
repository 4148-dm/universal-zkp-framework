#!/usr/bin/env bash
# Rebuilds everything that is not stored in git: Node/Python deps, circom, compiled circuits, proving keys.
set -euo pipefail
cd "$(dirname "$0")/.."
npm install --no-audit --no-fund
pip install -r requirements.txt cryptography
if ! command -v circom >/dev/null; then
  curl -L -o /tmp/circom https://github.com/iden3/circom/releases/download/v2.2.3/circom-linux-amd64
  chmod +x /tmp/circom && sudo mv /tmp/circom /usr/local/bin/circom
fi
circom --version
test -f snarkjs_proofs/pot12_final.ptau || { echo "MISSING snarkjs_proofs/pot12_final.ptau"; exit 1; }
for c in identity transaction trust; do
  npm run compile:$c
  npm run setup:$c
  npm run zkey:contribute:$c
  npm run vkey:$c
done
npx snarkjs r1cs info snarkjs_proofs/identity/identity_verification.r1cs   | grep Constraints
npx snarkjs r1cs info snarkjs_proofs/trust/trust_verification.r1cs         | grep Constraints
npx snarkjs r1cs info snarkjs_proofs/transaction/transaction_validation.r1cs | grep Constraints
echo "REBUILD OK (expect constraints 517, 1122, 737)"
