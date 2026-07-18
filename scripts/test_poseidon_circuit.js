const circomlib = require("circomlibjs");

async function main(){

    const poseidon = await circomlib.buildPoseidon();

    let hash = poseidon([
        7659,
        493662
    ]);

    console.log(
        poseidon.F.toString(hash)
    );
}

main();
