
const wc  = require("./witness_calculator.js");
const { readFileSync, writeFile } = require("fs");

if (process.argv.length != 5) {
    console.log("Usage: node generate_witness.js <file.wasm> <input.json> <output.wtns>");
    process.exit(1);
}

const input = JSON.parse(readFileSync(process.argv[3], "utf8"));

console.log("=== INPUT DEBUG ===");
console.log(input);
console.log("===================");

const buffer = readFileSync(process.argv[2]);

wc(buffer).then(async witnessCalculator => {
    try {
        const buff = await witnessCalculator.calculateWTNSBin(input, 0);

        writeFile(process.argv[4], buff, function(err) {
            if (err) throw err;
        });

        console.log("Witness generation SUCCESS");
    } catch (err) {
        console.error("❌ Witness generation FAILED");
        console.error(err);
        process.exit(1);
    }
});
