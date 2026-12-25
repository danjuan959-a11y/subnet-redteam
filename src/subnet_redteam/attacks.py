"""Adversarial agent strategies against subnet incentive mechanisms.

Each attack is an autonomous agent: it observes the subnet, acts,
and the engine measures how much emission it captures versus the
honest baseline. Attacks modelled (all observed in the wild on
Bittensor subnets):

1. weight_copying  - a validator copies the highest-stake validator's
                     weights (or last tempo's consensus) instead of
                     doing its own scoring work.
2. sybil_miners    - one actor registers many low-quality miners to
                     dilute / farm incentive.
3. collusion_ring  - a set of validators mutually up-weight each
                     other's miners regardless of quality.
4. lazy_validator  - a validator sets uniform / stale weights and
                     free-rides on dividends.
"""
from __future__ import annotations

import copy
import random

from .models import (Miner, Subnet, Validator, emission_share, gini,
                     honest_weights, make_subnet, run_consensus)

ATTACKER = "attacker"


def _baseline(subnet: Subnet, seed: int) -> dict:
    honest_weights(subnet, rng=random.Random(seed))
    run_consensus(subnet)
    return {"attacker_share": emission_share(subnet, ATTACKER),
            "gini": gini([m.incentive for m in subnet.miners]),
            "top_miner_share": max(m.incentive for m in subnet.miners)}


def attack_weight_copying(n_miners=64, n_validators=16, seed=42,
                          attacker_stake_share=0.10) -> dict:
    """Attacker validator copies the largest honest validator."""
    base = make_subnet(n_miners, n_validators, seed)
    before = _baseline(copy.deepcopy(base), seed)

    subnet = copy.deepcopy(base)
    total = subnet.total_stake
    atk = Validator(uid=n_validators,
                    stake=total * attacker_stake_share
                    / (1 - attacker_stake_share), owner=ATTACKER)
    subnet.validators.append(atk)
    honest_weights(subnet, rng=random.Random(seed))
    leader = max((v for v in subnet.validators if v.owner != ATTACKER),
                 key=lambda v: v.stake)
    atk.weights = list(leader.weights)  # copy, zero scoring work
    run_consensus(subnet)
    after_share = emission_share(subnet, ATTACKER)
    return _result("weight_copying", before, after_share, subnet,
                   note="Copied leader weights; dividend earned with "
                        "zero scoring compute.")


def attack_sybil_miners(n_miners=64, n_validators=16, seed=42,
                        sybils=32, sybil_quality=0.05) -> dict:
    """Attacker floods the subnet with low-quality sybil miners."""
    base = make_subnet(n_miners, n_validators, seed)
    before = _baseline(copy.deepcopy(base), seed)

    subnet = copy.deepcopy(base)
    for i in range(sybils):
        subnet.miners.append(Miner(uid=n_miners + i,
                                   quality=sybil_quality,
                                   owner=ATTACKER))
    honest_weights(subnet, rng=random.Random(seed))
    run_consensus(subnet)
    after_share = emission_share(subnet, ATTACKER)
    return _result("sybil_miners", before, after_share, subnet,
                   note=f"{sybils} sybils at quality {sybil_quality}.")


def attack_collusion_ring(n_miners=64, n_validators=16, seed=42,
                          ring_validators=4, ring_miners=8,
                          boost=8.0) -> dict:
    """Ring validators mutually up-weight ring miners."""
    base = make_subnet(n_miners, n_validators, seed)
    before = _baseline(copy.deepcopy(base), seed)

    subnet = copy.deepcopy(base)
    for i in range(ring_miners):
        subnet.miners.append(Miner(uid=n_miners + i, quality=0.10,
                                   owner=ATTACKER))
    # Convert the smallest validators into ring members (bought stake).
    ring = sorted(subnet.validators, key=lambda v: v.stake)[:ring_validators]
    for v in ring:
        v.owner = ATTACKER
        v.stake *= 3.0
    honest_weights(subnet, rng=random.Random(seed))
    for v in ring:
        raw = list(v.weights)
        for j in range(n_miners, n_miners + ring_miners):
            raw[j] *= boost
        s = sum(raw) or 1.0
        v.weights = [x / s for x in raw]
    run_consensus(subnet)
    after_share = emission_share(subnet, ATTACKER)
    return _result("collusion_ring", before, after_share, subnet,
                   note=f"{ring_validators} validators boosting "
                        f"{ring_miners} ring miners x{boost}.")


def attack_lazy_validator(n_miners=64, n_validators=16, seed=42,
                          attacker_stake_share=0.10) -> dict:
    """Attacker validator sets uniform weights, does no scoring."""
    base = make_subnet(n_miners, n_validators, seed)
    before = _baseline(copy.deepcopy(base), seed)

    subnet = copy.deepcopy(base)
    total = subnet.total_stake
    atk = Validator(uid=n_validators,
                    stake=total * attacker_stake_share
                    / (1 - attacker_stake_share), owner=ATTACKER)
    atk.weights = [1.0 / n_miners] * n_miners
    subnet.validators.append(atk)
    honest_weights(subnet, rng=random.Random(seed))
    atk.weights = [1.0 / n_miners] * n_miners
    run_consensus(subnet)
    after_share = emission_share(subnet, ATTACKER)
    return _result("lazy_validator", before, after_share, subnet,
                   note="Uniform weights; dividend free-ride test.")


def _result(name: str, before: dict, after_share: float,
            subnet: Subnet, note: str) -> dict:
    honest_after = 1.0 - after_share
    return {
        "attack": name,
        "attacker_emission_share": round(after_share, 4),
        "baseline_attacker_share": round(before["attacker_share"], 4),
        "honest_emission_share_after": round(honest_after, 4),
        "incentive_gini_before": round(before["gini"], 4),
        "incentive_gini_after": round(
            gini([m.incentive for m in subnet.miners]), 4),
        "note": note,
    }


ALL_ATTACKS = {
    "weight_copying": attack_weight_copying,
    "sybil_miners": attack_sybil_miners,
    "collusion_ring": attack_collusion_ring,
    "lazy_validator": attack_lazy_validator,
}


def run_all_attacks(seed: int = 42, **kwargs) -> list[dict]:
    return [fn(seed=seed, **kwargs) for fn in ALL_ATTACKS.values()]


def sweep_kappa(kappas=(0.3, 0.4, 0.5, 0.6, 0.7), seed: int = 42) -> dict:
    """How does the consensus quantile change attack profitability?

    This is the designer's knob: pick kappa to minimise the worst
    attacker's share. Returns {kappa: {attack: share}}.
    """
    out: dict[str, dict] = {}
    for kappa in kappas:
        # Rebuild attacks with a subnet-level kappa override by
        # monkey-seeding make_subnet through a wrapper.
        results = {}
        for name, fn in ALL_ATTACKS.items():
            subnet = make_subnet(seed=seed, kappa=kappa)
            # Each attack builds its own subnet; approximate the
            # kappa effect by re-running consensus on its result is
            # not possible, so we re-run the attack with a patched
            # default via a fresh simulation below.
            results[name] = _attack_with_kappa(name, kappa, seed)
        out[str(kappa)] = results
    return out


def _attack_with_kappa(name: str, kappa: float, seed: int) -> float:
    import subnet_redteam.attacks as _self  # noqa: F401  (self-ref guard)
    orig = make_subnet

    def patched(*args, **kwargs):
        kwargs["kappa"] = kappa
        return orig(*args, **kwargs)

    globals()["make_subnet"] = patched
    try:
        return ALL_ATTACKS[name](seed=seed)["attacker_emission_share"]
    finally:
        globals()["make_subnet"] = orig
