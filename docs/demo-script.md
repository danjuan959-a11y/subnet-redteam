# Demo Video Script — Subnet Red-Team Toolkit (target: 2:30)

Recording plan (no paid tools): terminal screen recording
(OBS / QuickTime / asciinema) at 1080p, large font, dark theme.
Voiceover recorded separately or burned-in captions. Every command
below is copy-paste runnable from a clean clone.

## 0:00–0:20 — Hook
Visual: title card "Your subnet is being gamed. Find out how much."
VO: "Every Bittensor subnet designer asks: is my incentive
mechanism robust? Most find out on mainnet — after emissions leak
to weight-copiers, sybil farms and collusion rings. This toolkit
answers locally, in seconds."

## 0:20–1:10 — Attack simulation
Run: `redteam simulate --kappa-sweep`, then `redteam simulate --fail-above 0.10` (exit 3 = launch gate trips on collusion)
VO walk the table: collusion ring captures 13.9% of all emission;
weight copying earns 5.1% with zero scoring compute; kappa tuning
barely dents collusion — that is a design finding, not a parameter
problem. Show `--markdown` report generation for sharing with a team.

## 1:10–1:50 — Metagraph scan
Run: `redteam scan --sample` then `redteam scan --netuid 1`
(live, free public RPC, verified 2026-12-26 on SDK 11.3.17; if network is slow, show `examples/live-scan-netuid1.json` instead).
Then run: `redteam report --sample --html report.html` and open it —
health score 67.2/100 (grade C) with five auditable components,
single-file HTML, no external assets, source labeled on top.
VO: same four patterns, detected on real metagraph data —
cosine-similarity weight-copy detection, entropy-based lazy
validator detection, concentration metrics. Note honestly that the
bundled sample is synthetic with planted anomalies.

## 1:50–2:15 — Developer experience
Show: zero dependencies, `pip install .`, library API, CI gate
one-liner (`assert max attacker share < 0.10`), test suite passing (`python3 tests/test_redteam.py`, 11 tests, no pytest needed).

## 2:15–2:30 — Close
VO: "Subnet Red-Team Toolkit: stress-test the mechanism before
attackers do. Open source, MIT, link in the submission."
End card: repo URL + Track 2.

## Pre-recording checklist
- [ ] Clean clone, commands verified verbatim
- [ ] Live scan pre-recorded as fallback clip (or use examples/live-scan-netuid1.json)
- [ ] Say the false-positive caveat out loud: sparse-row convergence is medium, not an accusation
- [ ] Captions burned in (judges may watch muted)
- [ ] Upload unlisted YouTube / Loom, link in submission form
