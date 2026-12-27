# Pitch — Subnet Red-Team Toolkit
Track 2: Developer Tools & Infrastructure

## Problem
Subnet incentive mechanisms are economic systems under adversarial
pressure, but designers have no standard way to stress-test them
before launch. Weight copying, sybil farming, collusion rings and
lazy validators are documented, recurring failure modes — discovered
after emissions have already leaked.

## Product
An open-source, zero-dependency toolkit with two halves:
1. **Adversarial simulation** — four autonomous attacker agents run
   against a Yuma-Consensus-style model; output is the exact share
   of emission each attack captures, plus a kappa sweep showing
   which consensus setting minimises worst-case attacker profit.
2. **Metagraph anomaly scanning** — the same patterns detected on
   live (free public RPC) or snapshot metagraphs, severity-ranked.

## Why now / why us
128+ subnets, new ones launching weekly, each re-learning the same
gaming lessons. A red-team tool is the missing testing-framework
layer the Track 2 brief explicitly calls for ("simulate network
conditions locally to stress-test miners, validators, and edge
cases" + "monitoring and analytics ... consensus anomalies").

## Go-to-market
- Free MIT open source; adoption via subnet launch checklists and CI
  gates ("fail the launch if any attack captures >10%").
- Roadmap: bit-exact subtensor parity mode, historical metagraph
  diffing, hosted scan reports per netuid, attack library
  contributions from subnet teams.
- Sustainability: hosted monitoring tier for subnet owners;
  the core stays free.

## Ask
Track 2 prize + feedback from subnet teams in the Federation
community to prioritise the attack library.

## Evidence (verified 2026-12-26)

- Default simulation: collusion ring captures 13.9% of emission,
  weight copying 5.1%, lazy validator 4.4%, sybil miners 3.1%;
  kappa sweep 0.3-0.7 barely moves collusion (14.2% -> 13.8%).
- Live scan of netuid 1 via free public RPC (bittensor 11.3.17):
  11 validators / 245 miners, top validator 75.8% of validator
  stake, 2 permit-holders with no weight row, sparse-row weight
  convergence reported at medium severity with a corroboration
  note (not an accusation). Captured in
  `examples/live-scan-netuid1.json`.
- Health score + single-file HTML dashboard (`report --sample --html`:
  sample health 67.2/100, grade C, five auditable components) and a free
  Taoswap public-API backup source with automatic RPC degradation
  (`--source auto/rpc/taoswap`, source labelled in every output).
- Zero required dependencies; 11 tests, no pytest needed; CI gates
  via `--fail-above` / `--fail-on` exit codes.
