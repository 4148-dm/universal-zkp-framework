const circomlibjs = require("circomlibjs");

async function main() {
    const poseidon = await circomlibjs.buildPoseidon();

    const inputs = process.argv.slice(2).map(BigInt);

    const hash = poseidon(inputs);

    console.log(poseidon.F.toString(hash));
}

main();
