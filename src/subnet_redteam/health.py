"""Composite subnet health score (0-100), transparent by design.

The score is a weighted mean of five component subscores, each
0-100 (100 = no signal of that failure mode). Weights:

    concentration   30%  stake / incentive HHI and top shares
    weight_copying  25%  near-identical validator weight rows
    lazy_validators 15%  near-uniform (max-entropy) weight rows
    sybil_clusters  15%  identical-incentive miner clusters
    participation   15%  permit holders setting no weights,
                         plus entropy excess of lazy rows

Every component reports its subscore, weight, and the exact
inputs that produced it, so a subnet owner can audit or re-weight
the score instead of trusting a black box. This is a triage
signal from one metagraph snapshot, not a verdict: honest
convergence looks like copying, identical incentive is a weak
sybil signal, and concentration may be by design (e.g. an owner
validator). See README "Health score" for the full formula.
"""
from __future__ import annotations

WEIGHTS = {
    "concentration": 0.30,
    "weight_copying": 0.25,
    "lazy_validators": 0.15,
    "sybil_clusters": 0.15,
    "participation": 0.15,
}


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _grade(score: float) -> str:
    for cut, grade in ((85, "A"), (70, "B"), (55, "C"), (40, "D")):
        if score >= cut:
            return grade
    return "F"


def health_score(scan: dict) -> dict:
    """Score a scan_metagraph() result. Pure function of the scan
    dict, so it works identically on live, snapshot, Taoswap, and
    synthetic-sample scans."""
    findings = scan.get("findings", [])
    conc = scan.get("concentration", {})
    n_val = max(1, scan.get("n_validators", 0))

    def by_type(kind: str) -> list[dict]:
        return [f for f in findings if f["type"] == kind]

    # --- concentration: worst of stake/incentive HHI, scaled so
    # HHI <= 0.05 (very diffuse) scores 100 and >= 0.60 scores 0.
    worst_hhi = max(conc.get("stake_hhi", 0.0),
                    conc.get("incentive_hhi", 0.0))
    conc_score = 100.0 * (1.0 - _clamp((worst_hhi - 0.05) / 0.55))

    # --- weight copying: high-severity pairs cost 35 each;
    # medium (sparse-row) pairs cost 12 * sqrt(count) -- honest
    # convergence on few earning miners produces many medium
    # pairs at once (live netuid 1: 15+), so they must not sum
    # linearly to a zero score. Capped at 100.
    copies = by_type("weight_copying_suspect")
    n_high = sum(1 for f in copies if f["severity"] == "high")
    n_medium = len(copies) - n_high
    copy_penalty = min(100.0, 35.0 * n_high
                       + 12.0 * (n_medium ** 0.5))
    copy_score = 100.0 - copy_penalty

    # --- lazy validators: share of validators with near-uniform
    # rows; half the validator set lazy scores 0.
    lazy = by_type("lazy_validator_suspect")
    lazy_score = 100.0 * (1.0 - _clamp(len(lazy) / n_val * 2.0))

    # --- sybil clusters: each identical-incentive cluster costs
    # 25 plus 2 per miner in it, capped at 100 (weak signal, so
    # a single small cluster only dents the score).
    clusters = by_type("sybil_cluster_suspect")
    sybil_penalty = min(100.0, sum(
        25.0 + 2.0 * len(f.get("miner_uids", [])) for f in clusters))
    sybil_score = 100.0 - sybil_penalty

    # --- participation / entropy: permit holders with no weight
    # row (share of validators, half absent scores 0) plus the
    # mean entropy excess of lazy rows above the 0.98 flag line.
    absent = by_type("validator_no_weights")
    absent_penalty = _clamp(len(absent) / n_val * 2.0) * 70.0
    entropy_excess = (sum(max(0.0, f.get("entropy_ratio", 0.98) - 0.98)
                          for f in lazy) / len(lazy)) if lazy else 0.0
    entropy_penalty = _clamp(entropy_excess / 0.02) * 30.0
    participation_score = 100.0 - min(100.0, absent_penalty
                                      + entropy_penalty)

    components = {
        "concentration": {
            "score": round(conc_score, 1),
            "inputs": {"worst_hhi": worst_hhi,
                       "stake_hhi": conc.get("stake_hhi"),
                       "incentive_hhi": conc.get("incentive_hhi"),
                       "top_validator_stake_share":
                           conc.get("top_validator_stake_share")}},
        "weight_copying": {
            "score": round(copy_score, 1),
            "inputs": {"pairs_flagged": len(copies),
                       "high_severity": sum(
                           1 for f in copies
                           if f["severity"] == "high")}},
        "lazy_validators": {
            "score": round(lazy_score, 1),
            "inputs": {"lazy_validators": len(lazy),
                       "n_validators": scan.get("n_validators", 0)}},
        "sybil_clusters": {
            "score": round(sybil_score, 1),
            "inputs": {"clusters": len(clusters),
                       "miners_in_clusters": sum(
                           len(f.get("miner_uids", []))
                           for f in clusters)}},
        "participation": {
            "score": round(participation_score, 1),
            "inputs": {"validators_no_weights": len(absent),
                       "mean_lazy_entropy_excess":
                           round(entropy_excess, 4)}},
    }
    total = sum(components[k]["score"] * WEIGHTS[k] for k in WEIGHTS)
    for key, comp in components.items():
        comp["weight"] = WEIGHTS[key]
    return {"score": round(total, 1), "grade": _grade(total),
            "components": components,
            "note": "Triage signal from one snapshot, not a "
                    "verdict; see README for formula and limits."}
