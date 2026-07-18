// zkp_engine/poseidon_helper.js
const circomlibjs = require("circomlibjs");

async function main() {
  const inputs = JSON.parse(process.argv[2]);
  const poseidon = await circomlibjs.buildPoseidon();
  const F = poseidon.F;

  const hashBytes = poseidon(inputs.map(x => BigInt(x)));
  const result = F.toString(hashBytes);   // <-- NOT F.toObject(hash).toString()

  console.log(result);
}

main();
