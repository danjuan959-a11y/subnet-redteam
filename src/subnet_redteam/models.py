"""Core data models for the subnet incentive simulation.

The model is a deliberately small, dependency-free approximation of
Bittensor's Yuma Consensus (YC): validators hold stake and set weight
vectors over miners; consensus clips each miner's weights at a
stake-weighted quantile (kappa), incentives are the normalized
stake-weighted clipped weights, and validator dividends reward
validators whose weights agree with consensus.

It is NOT a bit-exact reimplementation of subtensor. It exists so
subnet designers can stress-test incentive mechanisms against
adversarial strategies before those strategies are used on mainnet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import random


@dataclass
class Miner:
    uid: int
    quality: float          # true commodity quality in [0, 1]
    owner: str = "honest"   # actor id that controls this miner
    incentive: float = 0.0


@dataclass
class Validator:
    uid: int
    stake: float
    owner: str = "honest"
    dividend: float = 0.0
    # weights[validator] is a list over miner uids, rows sum to 1.
    weights: list[float] = field(default_factory=list)


@dataclass
class Subnet:
    miners: list[Miner]
    validators: list[Validator]
    kappa: float = 0.5        # consensus quantile (YC uses ~0.5)
    tempo: int = 0

    @property
    def total_stake(self) -> float:
        return sum(v.stake for v in self.validators) or 1.0


def make_subnet(n_miners: int = 64, n_validators: int = 16,
                seed: int = 42, kappa: float = 0.5) -> Subnet:
    """Create a synthetic subnet: log-normal quality, Pareto stake."""
    rng = random.Random(seed)
    miners = []
    for i in range(n_miners):
        q = min(1.0, max(0.01, rng.lognormvariate(-1.2, 0.7)))
        miners.append(Miner(uid=i, quality=q))
    validators = []
    for i in range(n_validators):
        stake = rng.paretovariate(1.4) * 1000.0
        validators.append(Validator(uid=i, stake=stake))
    return Subnet(miners=miners, validators=validators, kappa=kappa)


def honest_weights(subnet: Subnet, noise: float = 0.15,
                   rng: random.Random | None = None) -> None:
    """Every validator scores miners by true quality plus noise."""
    rng = rng or random.Random(0)
    for v in subnet.validators:
        raw = [max(0.0, m.quality * (1.0 + rng.gauss(0, noise)))
               for m in subnet.miners]
        s = sum(raw) or 1.0
        v.weights = [x / s for x in raw]


def _stake_weighted_quantile(pairs: list[tuple[float, float]],
                             q: float) -> float:
    """pairs = (weight, stake_share). Return weight at quantile q."""
    ordered = sorted(pairs, key=lambda p: p[0])
    acc = 0.0
    for weight, share in ordered:
        acc += share
        if acc >= q:
            return weight
    return ordered[-1][0] if ordered else 0.0


def run_consensus(subnet: Subnet) -> dict:
    """One Yuma-style consensus round. Mutates incentives/dividends."""
    total = subnet.total_stake
    n = len(subnet.miners)
    consensus = [0.0] * n
    clipped: list[list[float]] = []
    for j in range(n):
        pairs = [(v.weights[j] if j < len(v.weights) else 0.0,
                  v.stake / total) for v in subnet.validators]
        consensus[j] = _stake_weighted_quantile(pairs, subnet.kappa)
    for v in subnet.validators:
        row = [min(v.weights[j] if j < len(v.weights) else 0.0,
                   consensus[j]) for j in range(n)]
        clipped.append(row)
    incentive_raw = [0.0] * n
    for v, row in zip(subnet.validators, clipped):
        share = v.stake / total
        for j in range(n):
            incentive_raw[j] += share * row[j]
    s = sum(incentive_raw) or 1.0
    for m, val in zip(subnet.miners, incentive_raw):
        m.incentive = val / s
    # Dividends: agreement of clipped weights with incentive vector.
    div_raw = []
    for v, row in zip(subnet.validators, clipped):
        agree = sum(math.sqrt(max(r, 0.0) * max(m.incentive, 0.0))
                    for r, m in zip(row, subnet.miners))
        div_raw.append(v.stake * agree)
    ds = sum(div_raw) or 1.0
    for v, d in zip(subnet.validators, div_raw):
        v.dividend = d / ds
    subnet.tempo += 1
    return {"consensus": consensus,
            "incentives": [m.incentive for m in subnet.miners],
            "dividends": [v.dividend for v in subnet.validators]}


def gini(values: list[float]) -> float:
    if not values or sum(values) == 0:
        return 0.0
    xs = sorted(values)
    n = len(xs)
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * sum(xs)) - (n + 1) / n


def emission_share(subnet: Subnet, owner: str) -> float:
    """Miner incentive + validator dividend captured by one actor."""
    return (sum(m.incentive for m in subnet.miners if m.owner == owner)
            + sum(v.dividend for v in subnet.validators
                  if v.owner == owner)) / 2.0
