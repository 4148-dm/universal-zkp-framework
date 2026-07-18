# System Design Notes

## Universal Verification Philosophy

All domains reduce verification to a common pipeline:

1. Build a domain claim as constrained arithmetic statement.
2. Encode the statement as a Circom circuit.
3. Generate witness from private and public inputs.
4. Produce Groth16 proof and verify against public signals.
5. Feed verification result into domain-specific control logic.

This keeps cryptographic validation consistent while preserving domain-specific semantics.

## Domain Mapping

- Blockchain: hidden balance transition correctness.
- IoT: hidden device secret bound to public commitment.
- VANET: hidden trust relation bound to public trust signal.

## Experimental Dimensions

- Number of nodes and rounds.
- Malicious ratio.
- Network latency and jitter.
- Circuit complexity variants.

## Suggested Thesis Evaluation Plan

1. Baseline latency and success rate at low scale.
2. Increase simulation rounds and node count.
3. Compare malicious vs non-malicious rates.
4. Compare per-domain verification overhead.
5. Evaluate communication overhead growth curve.
