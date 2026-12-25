# Subnet Red-Team Toolkit

**Red-team your Bittensor subnet's incentive mechanism before attackers do.**

Every subnet designer asks: *"Is my incentive mechanism robust?"*
Most find out the expensive way — on mainnet, after emissions have
already leaked to weight-copiers, sybil farms, and collusion rings.

This toolkit answers the question locally, in seconds, with zero
required dependencies:

1. **Adversarial simulation** — autonomous attacker agents run four
   real attack strategies (weight copying, sybil miners, collusion
   rings, lazy validators) against a Yuma-Consensus-style incentive
   model, and report exactly how much emission each attack captures.
2. **Metagraph anomaly scanning** — the same four patterns detected
   on a live or snapshot metagraph: near-identical weight vectors,
   uniform-weight validators, stake/emission concentration, and
   sybil-like miner clusters.
3. **Designer's knob sweep** — vary the consensus quantile (kappa)
   and see which setting minimises worst-case attacker profit for
   your stake distribution.
4. **Health score + HTML dashboard** — every scan produces a
   transparent 0-100 composite health score (formula below), and
   one command renders attacks + scan into a single-file HTML
   report you can attach to a launch review.

Built for the **2026 Bittensor Global Hackathon, Track 2: Developer
Tools & Infrastructure** (testing frameworks + monitoring/analytics).

## For judges: 60-second path

```bash
PYTHONPATH=src python3 -m subnet_redteam.cli simulate --kappa-sweep
PYTHONPATH=src python3 -m subnet_redteam.cli scan --sample
PYTHONPATH=src python3 -m subnet_redteam.cli report --sample --html report.html
PYTHONPATH=src python3 tests/test_redteam.py
```

No install, no API key, no wallet. Then, if you want real chain
data: `redteam scan --netuid 1` reads the free public Finney RPC
(optional SDK: `pip install .[live]`, verified 2026-12-26 against
bittensor SDK 11.3.17) and **automatically falls back to the free
Taoswap public API** if the RPC or SDK is unavailable — no key,
no account, and the report's `source` field always names which
source actually served the data. A captured live report is in
`examples/live-scan-netuid1.json`; a rendered dashboard is in
`examples/sample-report.html`.

| Judging criterion | Where to see it |
|---|---|
| Usefulness (30%) | Attack table above; `simulate --fail-above 0.10` as a pre-launch CI gate; live scan of any netuid |
| Technical (25%) | Yuma-style consensus model + 4 attacker agents (`attacks.py`); cosine/entropy/HHI/Gini detectors (`scan.py`); SDK >=11 and legacy live paths |
| Developer experience (20%) | Zero required dependencies; one command per job; JSON/Markdown output; exit codes 0/2/3 for CI; library API below |
| Documentation (15%) | This README, `docs/pitch.md`, `docs/demo-script.md`, worked examples in `examples/`, honest limitations below |
| Innovation (10%) | Adversarial agents + the same patterns as live detectors, in one loop: simulate the attack, then scan for it on-chain |

## Quick start (30 seconds, no dependencies)

```bash
git clone <this-repo> && cd subnet-redteam
PYTHONPATH=src python3 -m subnet_redteam.cli simulate --kappa-sweep
PYTHONPATH=src python3 -m subnet_redteam.cli scan --sample
```

Or install it properly:

```bash
pip install .            # provides the `redteam` command
redteam simulate
redteam scan --sample
```

### Example output

```
Subnet Red-Team: attack simulation results
========================================================================
attack              attacker share   gini before  gini after
------------------------------------------------------------------------
weight_copying               5.1%         0.372       0.370
sybil_miners                 3.1%         0.372       0.507
collusion_ring              13.9%         0.372       0.400
lazy_validator               4.4%         0.372       0.354
========================================================================
```

Reading: a 4-validator collusion ring captures **13.9% of all
emission** in the default configuration — the single most
profitable attack, and the one kappa tuning barely dents. That is
the kind of number a subnet designer needs *before* launch, not
after.

```
Metagraph anomaly scan - netuid 0 (source: synthetic-sample ...)
[HIGH]   weight_copying_suspect: validators=[0, 11], cosine_similarity=1.0, min_weight_targets=48
[MEDIUM] lazy_validator_suspect: validator=10, entropy_ratio=1.0
[MEDIUM] stake_concentration: top_validator_stake_share=0.4796
[LOW]    sybil_cluster_suspect: miner_uids=[42..47], shared_incentive=0.004242
```

## Commands

| Command | What it does |
|---|---|
| `redteam simulate` | Run all four attacks on a synthetic subnet |
| `redteam simulate --kappa-sweep` | + attacker profit vs consensus quantile |
| `redteam simulate --markdown --out report.md` | Shareable Markdown report |
| `redteam simulate --json` | Machine-readable output for CI |
| `redteam scan --sample` | Scan the bundled synthetic sample (labelled) |
| `redteam scan --snapshot meta.json` | Scan your exported metagraph |
| `redteam scan --netuid 1` | Live scan: free public RPC, Taoswap API fallback |
| `redteam scan --netuid 1 --source taoswap` | Live scan via Taoswap only (no SDK needed) |
| `redteam scan --sample --html r.html` | + single-file HTML dashboard |
| `redteam report --sample --html r.html` | Attacks + scan + health, one HTML file |
| `redteam scan --netuid 1 --fail-on high` | Monitoring gate: exit 3 on high findings |
| `redteam simulate --fail-above 0.10` | Launch gate: exit 3 if any attack captures >10% |
| `redteam sample --out sample.json` | Write the sample snapshot |

Live scans connect to the **free public RPC endpoint**
(`wss://entrypoint-finney.opentensor.ai:443`, override with
`--network`) via the optional SDK (`pip install .[live]`) — no
API key, no wallet, no funds, read-only. Verified 2026-12-26
with bittensor 11.3.17 on netuid 1 (11 validators, 245 miners;
report in `examples/live-scan-netuid1.json`). The legacy SDK
path is kept as a fallback.

**Backup data source:** if the RPC or SDK is unavailable,
`--source auto` (the default) degrades to the **Taoswap public
API** (`https://api.taoswap.org/metagraph/{netuid}/` + `/weights/`,
free, no key or account, 600 req/min/IP; verified live on
netuid 1, 2026-12-26 — stake HHI 0.61 / top validator 77% vs
RPC 0.59 / 76%, same findings). `--source taoswap` uses it
directly with zero installed dependencies; `--source rpc`
disables the fallback. The `source` field in every output names
the source actually used, including the RPC error when a
fallback happened. Snapshot and sample paths never touch the
network.

## Health score (0-100, transparent)

Every scan includes a composite health score: a weighted mean of
five 0-100 component subscores (100 = no signal of that failure
mode). Each component ships its inputs in the JSON output, so
you can audit or re-weight it — no black box.

| Component | Weight | Formula |
|---|---|---|
| Concentration | 30% | `100 * (1 - clamp((worst HHI - 0.05) / 0.55))`, worst of stake/incentive HHI |
| Weight copying | 25% | `100 - min(100, 35*high_pairs + 12*sqrt(medium_pairs))` |
| Lazy validators | 15% | `100 * (1 - clamp(2 * lazy / validators))` |
| Sybil clusters | 15% | `100 - min(100, sum(25 + 2*miners per cluster))` |
| Participation / entropy | 15% | absent-permit share (70 pts) + lazy-row entropy excess over 0.98 (30 pts) |

Grades: A >= 85, B >= 70, C >= 55, D >= 40, F below. Medium
(sparse-row) copying pairs use a square root because honest
convergence on few earning miners produces many at once — live
netuid 1 flags 15+ medium pairs and zero high; a linear sum
would zero the component for a plausibly honest subnet.

**Limits:** this is a triage signal from one snapshot, not a
verdict. Concentration may be by design (owner validator),
identical incentive is a weak sybil signal, and copying suspects
need weight-set timing/bonds corroboration. Use it to decide
where to look, and to track one subnet over time — not to rank
strangers' subnets against each other.

### CI gate (copy-paste)

```yaml
- run: pip install .
- run: redteam simulate --fail-above 0.10   # fail the launch build
- run: redteam scan --sample --json --out scan.json
```

## Use it as a library

```python
from subnet_redteam import (health_score, render_html_report,
                            run_all_attacks, scan_metagraph,
                            sweep_kappa)

for r in run_all_attacks(seed=42):
    print(r["attack"], f"{r['attacker_emission_share']:.1%}")

# Gate your subnet launch in CI: fail if any attack captures > 10%
assert max(r["attacker_emission_share"]
           for r in run_all_attacks()) < 0.10
```

## How it works

```
            ┌────────────────────┐      ┌──────────────────────┐
 attacker   │  simulation engine │      │  anomaly scanner     │
 agents ───▶│  Yuma-style        │      │  cosine similarity   │◀─── live RPC /
 (4 attacks)│  consensus model   │      │  entropy, HHI, Gini  │     snapshot /
            └─────────┬──────────┘      └──────────┬───────────┘     sample
                      ▼                            ▼
              emission-share report        findings report
              (table / JSON / Markdown)    (severity-ranked)
```

- `models.py` — miners, validators, stake-weighted-quantile
  consensus clipping, incentive/dividend computation, Gini.
- `attacks.py` — the four attacker agents + kappa sweep.
- `scan.py` — metagraph detectors + live/snapshot/sample loaders.
- `health.py` — the transparent 0-100 composite health score.
- `taoswap.py` — free Taoswap public-API backup data source
  with automatic RPC degradation.
- `html_report.py` — single-file HTML dashboard (inline CSS/SVG,
  no JavaScript, no external assets).
- `report.py` — terminal, JSON, and Markdown rendering.
- `cli.py` — the `redteam` command.

## Honest limitations

- The consensus model is a **simplified approximation** of Yuma
  Consensus for mechanism stress-testing, not a bit-exact subtensor
  reimplementation. Relative attack profitability is the signal,
  not absolute emission numbers.
- The bundled sample metagraph is **synthetic with planted
  anomalies** and labelled as such in every output. Live scans use
  the real chain via public RPC.
- Identical-incentive sybil detection is a weak signal and is
  reported at low severity with a corroboration note.
- Near-identical weight rows can mean honest convergence on the
  few miners earning incentive, not copying. The scanner reports
  the row support size and only rates sparse-row matches medium;
  corroborate with weight-set timing and bonds before accusing
  anyone. Live findings are suspects at one block, not verdicts.

## Tests

```bash
python3 tests/test_redteam.py        # no pytest needed
PYTHONPATH=src python3 -m pytest tests/ -q
```

## License

MIT. Built during the 2026 Bittensor Global Hackathon; no
pre-existing code.
