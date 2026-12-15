#!/usr/bin/env node
/**
 * Persistent-process benchmark: separates the cost of the cryptography from the cost of
 * starting a new process for every call.
 *
 * Run from the PROJECT ROOT (needs the compiled circuits and node_modules, as for the normal simulation):
 *     node scripts/persistent_benchmark.js [N=200] [WARMUP=10]
 *
 * Part A  (in-process): witness / Groth16 prove / Groth16 verify through the snarkjs JavaScript API
 *         inside ONE long-running Node process. No process start-up in any timing.
 * Part B  (CLI): the same verification as Part A, on a proof generated in Part A, executed the way the
 *         simulation does it (`npx snarkjs groth16 verify ...` -> a new process each time).
 * Part C  (empty process): the cost of just starting `node` and `npx snarkjs` with no work.
 * Results are printed and written to results/persistent_benchmark_<hostname>.json
 */
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const snarkjs = require("snarkjs");
const circomlibjs = require("circomlibjs");

const N = parseInt(process.argv[2] || "200", 10);
const WARMUP = parseInt(process.argv[3] || "10", 10);
const CLI_RUNS = Math.min(30, N);
const ROOT = process.cwd();
const now = () => Number(process.hrtime.bigint()) / 1e6;

function stats(a) {
  const n = a.length, m = a.reduce((s, v) => s + v, 0) / n;
  const sd = n > 1 ? Math.sqrt(a.reduce((s, v) => s + (v - m) ** 2, 0) / (n - 1)) : 0;
  const s = [...a].sort((x, y) => x - y);
  return { n, mean: m, sd, median: s[Math.floor(n / 2)], min: s[0], max: s[n - 1] };
}
const fmt = (s) => `${s.mean.toFixed(2)} ± ${s.sd.toFixed(2)} ms (median ${s.median.toFixed(2)}, n=${s.n})`;

const CIRCUITS = [
  { domain: "IoT", name: "identity_verification", dir: "identity" },
  { domain: "VANET", name: "trust_verification", dir: "trust" },
  { domain: "Blockchain", name: "transaction_validation", dir: "transaction" },
];

function findZkey(dir, name) {
  for (const f of [`${name}_final.zkey`, `${name}_0001.zkey`, "circuit_final.zkey", "final.zkey"]) {
    if (fs.existsSync(path.join(dir, f))) return path.join(dir, f);
  }
  const any = fs.readdirSync(dir).filter((f) => f.endsWith(".zkey")).sort();
  return any.length ? path.join(dir, any[0]) : null;
}

function makeInput(domain, H, F) {
  const h = (xs) => F.toString(H(xs.map((x) => BigInt(x))));
  if (domain === "IoT") {
    const id = 123456789, nonce = 987654321;
    return { private_id: String(id), nonce: String(nonce), identity_commitment: h([id, nonce]) };
  }
  if (domain === "VANET") {
    const id = 555111, nonce = 424242, x = 1200, y = 800, speed = 60;
    return {
      vehicle_private_id: String(id), nonce: String(nonce),
      pos_x: String(x), pos_y: String(y), speed: String(speed),
      identity_commitment: h([id, nonce]), mobility_commitment: h([x, y, speed]),
    };
  }
  const before = 5000, amount = 700, fee = 3, after = before - amount - fee;
  return {
    sender_balance_before: String(before), transfer_amount: String(amount), fee: String(fee),
    sender_balance_after: String(after), state_commitment: h([before, amount, fee, after]),
  };
}

async function main() {
  const poseidon = await circomlibjs.buildPoseidon();
  const out = {
    host: os.hostname(), platform: `${os.type()} ${os.release()}`, cpu: os.cpus()[0].model,
    cores: os.cpus().length, node: process.version, snarkjs: JSON.parse(fs.readFileSync(path.join(ROOT, "node_modules", "snarkjs", "package.json"), "utf8")).version,
    N, WARMUP, circuits: {},
  };
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "zkbench-"));

  for (const c of CIRCUITS) {
    const dir = path.join(ROOT, "snarkjs_proofs", c.dir);
    const wasm = path.join(dir, `${c.name}_js`, `${c.name}.wasm`);
    const vkeyPath = path.join(dir, "verification_key.json");
    const zkey = fs.existsSync(dir) ? findZkey(dir, c.name) : null;
    if (!fs.existsSync(wasm) || !zkey || !fs.existsSync(vkeyPath)) {
      console.log(`[${c.domain}] SKIPPED: compiled artifacts missing (wasm/zkey/vkey) in ${dir}`);
      continue;
    }
    const vkey = JSON.parse(fs.readFileSync(vkeyPath, "utf8"));
    const input = makeInput(c.domain, poseidon, poseidon.F);
    const W = [], P = [], V = [];
    let last = null, allValid = true;

    for (let i = 0; i < N + WARMUP; i++) {
      const t0 = now();
      const wtns = { type: "mem" };
      await snarkjs.wtns.calculate(input, wasm, wtns);
      const t1 = now();
      const { proof, publicSignals } = await snarkjs.groth16.prove(zkey, wtns);
      const t2 = now();
      const ok = await snarkjs.groth16.verify(vkey, publicSignals, proof);
      const t3 = now();
      if (i >= WARMUP) { W.push(t1 - t0); P.push(t2 - t1); V.push(t3 - t2); allValid = allValid && ok; }
      last = { proof, publicSignals };
    }

    // Part B: identical verification through the CLI, new process each time
    const pf = path.join(tmp, `${c.name}_proof.json`), pubf = path.join(tmp, `${c.name}_public.json`);
    fs.writeFileSync(pf, JSON.stringify(last.proof)); fs.writeFileSync(pubf, JSON.stringify(last.publicSignals));
    const CLI = [];
    for (let i = 0; i < CLI_RUNS; i++) {
      const t = now();
      execFileSync("npx", ["snarkjs", "groth16", "verify", vkeyPath, pubf, pf], { stdio: "ignore" });
      CLI.push(now() - t);
    }

    const r = { witness: stats(W), prove: stats(P), verify_inprocess: stats(V), verify_cli: stats(CLI), all_valid: allValid };
    r.total_inprocess_ms = r.witness.mean + r.prove.mean + r.verify_inprocess.mean;
    out.circuits[c.domain] = r;
    console.log(`\n[${c.domain}] ${c.name}`);
    console.log(`  witness (in-process) : ${fmt(r.witness)}`);
    console.log(`  prove   (in-process) : ${fmt(r.prove)}`);
    console.log(`  verify  (in-process) : ${fmt(r.verify_inprocess)}   all valid: ${allValid}`);
    console.log(`  verify  (CLI, new process each call): ${fmt(r.verify_cli)}`);
    console.log(`  total in-process (w+p+v): ${r.total_inprocess_ms.toFixed(2)} ms`);
  }

  // Part C: empty-process cost
  const NODE0 = [], NPX0 = [];
  for (let i = 0; i < 20; i++) {
    let t = now(); execFileSync(process.execPath, ["-e", "0"], { stdio: "ignore" }); NODE0.push(now() - t);
    t = now(); try { execFileSync("npx", ["snarkjs", "--help"], { stdio: "ignore" }); } catch (e) { /* help exits non-zero on some versions */ } NPX0.push(now() - t);
  }
  out.empty_process = { node_e0: stats(NODE0), npx_snarkjs_help: stats(NPX0) };
  console.log(`\nEmpty process cost:  node -e 0 : ${fmt(out.empty_process.node_e0)}`);
  console.log(`                     npx snarkjs --help : ${fmt(out.empty_process.npx_snarkjs_help)}`);

  fs.mkdirSync(path.join(ROOT, "results"), { recursive: true });
  const file = path.join(ROOT, "results", `persistent_benchmark_${os.hostname()}.json`);
  fs.writeFileSync(file, JSON.stringify(out, null, 2));
  console.log(`\nSaved ${file}`);
  process.exit(0); // snarkjs keeps worker threads alive
}
main().catch((e) => { console.error(e); process.exit(1); });
