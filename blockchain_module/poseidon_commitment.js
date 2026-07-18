const circomlib = require("circomlibjs");

async function main(){

    const poseidon = await circomlib.buildPoseidon();

    const input = JSON.parse(process.argv[2]);

    const hash = poseidon(
        input.inputs
    );

    console.log(
        poseidon.F.toString(hash)
    );
}

main();

