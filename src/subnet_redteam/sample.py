"""Bundled SYNTHETIC sample metagraph for demos and tests.

This is generated data with planted anomalies (one weight-copying
pair, one lazy validator, one sybil-like cluster). It is NOT real
chain data and is labelled as such everywhere it surfaces.
"""
from __future__ import annotations

import random


def sample_metagraph(seed: int = 7) -> dict:
    rng = random.Random(seed)
    n_miners, n_validators = 48, 12
    quality = [rng.lognormvariate(-1.2, 0.7) for _ in range(n_miners)]
    validators = []
    for uid in range(n_validators):
        raw = [max(0.0, q * (1 + rng.gauss(0, 0.15))) for q in quality]
        s = sum(raw)
        validators.append({
            "uid": uid,
            "stake": round(rng.paretovariate(1.4) * 1000, 2),
            "dividend": round(rng.random() / n_validators, 6),
            "weights": [round(x / s, 6) for x in raw],
        })
    # Planted anomaly 1: validator 11 copies validator 0 exactly.
    validators[11]["weights"] = list(validators[0]["weights"])
    # Planted anomaly 2: validator 10 is lazy (uniform weights).
    validators[10]["weights"] = [round(1 / n_miners, 6)] * n_miners
    miners = []
    for uid in range(n_miners):
        miners.append({"uid": uid,
                       "incentive": round(quality[uid] / sum(quality), 6)})
    # Planted anomaly 3: six sybil-like miners, identical incentive.
    for uid in range(42, 48):
        miners[uid]["incentive"] = 0.004242
    return {"netuid": 0, "source": "synthetic-sample (NOT real chain data)",
            "validators": validators, "miners": miners}
