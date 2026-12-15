"""
ECDSA/SHA-256 baseline timed two ways, so it can be compared like-for-like with the zk-SNARK pipeline:

  1. IN-PROCESS : keygen + sign + verify via zkp_engine.ecdsa_baseline inside one running interpreter
                  (compare with the in-process snarkjs numbers from scripts/persistent_benchmark.js)
  2. NEW PROCESS: the same keygen + sign + verify executed in a freshly started Python interpreter
                  per authentication (includes interpreter start-up + importing `cryptography`);
                  compare with the CLI-per-call zk-SNARK numbers.
  3. EMPTY PROCESS: starting Python and doing nothing (the process floor).

Run from the PROJECT ROOT:   python3 scripts/ecdsa_overhead.py [N_INPROCESS=2000] [N_SPAWN=50]
Writes results/ecdsa_overhead_<hostname>.json
"""
from __future__ import annotations

import json
import platform
import socket
import statistics as st
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from zkp_engine import ecdsa_baseline as eb  # noqa: E402

N_IN = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
N_SP = int(sys.argv[2]) if len(sys.argv) > 2 else 50


def stats(a):
    return {"n": len(a), "mean": st.fmean(a), "sd": st.stdev(a) if len(a) > 1 else 0.0,
            "median": st.median(a), "min": min(a), "max": max(a)}


def line(label, s):
    print(f"  {label:<34}{s['mean']:.4f} ± {s['sd']:.4f} ms (median {s['median']:.4f}, n={s['n']})")


# 1. in-process
for _ in range(50):  # warm-up
    eb.run_ecdsa_auth("w", "baseline", {"node_id": "w", "nonce": 1})
tot, kg, sg, vf = [], [], [], []
for i in range(N_IN):
    r = eb.run_ecdsa_auth(f"n{i}", "baseline", {"node_id": f"n{i}", "nonce": i})
    tot.append(r.total_time_ms); kg.append(r.keygen_time_ms); sg.append(r.sign_time_ms); vf.append(r.verify_time_ms)

# 2. new interpreter per authentication
CODE = (
    "from cryptography.hazmat.primitives.asymmetric import ec\n"
    "from cryptography.hazmat.primitives import hashes\n"
    "k=ec.generate_private_key(ec.SECP256R1());m=b'payload'\n"
    "s=k.sign(m,ec.ECDSA(hashes.SHA256()));k.public_key().verify(s,m,ec.ECDSA(hashes.SHA256()))\n"
)
spawn, empty = [], []
for _ in range(N_SP):
    t = time.perf_counter(); subprocess.run([sys.executable, "-c", CODE], check=True); spawn.append((time.perf_counter() - t) * 1000)
    t = time.perf_counter(); subprocess.run([sys.executable, "-c", "pass"], check=True); empty.append((time.perf_counter() - t) * 1000)

out = {"host": socket.gethostname(), "python": platform.python_version(), "platform": platform.platform(),
       "inprocess_total": stats(tot), "inprocess_keygen": stats(kg), "inprocess_sign": stats(sg),
       "inprocess_verify": stats(vf), "newprocess_total": stats(spawn), "empty_python_process": stats(empty)}
print(f"\nECDSA/SHA-256 (P-256) on {out['host']}")
line("in-process keygen+sign+verify", out["inprocess_total"])
line("  of which verify", out["inprocess_verify"])
line("new process per authentication", out["newprocess_total"])
line("empty Python process", out["empty_python_process"])
(ROOT / "results").mkdir(exist_ok=True)
fn = ROOT / "results" / f"ecdsa_overhead_{out['host']}.json"
fn.write_text(json.dumps(out, indent=2)); print(f"\nSaved {fn}")
