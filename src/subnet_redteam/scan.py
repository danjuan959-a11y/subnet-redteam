"""Metagraph anomaly scanner.

Detects the same attack patterns the simulator models, but on a
real (or snapshot) metagraph:

- weight-copying validators  (near-identical weight vectors)
- lazy validators            (near-uniform weight vectors)
- stake / emission concentration (HHI + Gini)
- sybil-like miner clusters  (near-identical incentive + weights
                              received profile)

Data sources, in order of preference:
1. Live metagraph via the optional `bittensor` SDK against the
   free public Finney RPC endpoint (no API key, no wallet).
2. A JSON snapshot exported by the user (see examples/).
3. The bundled synthetic sample, clearly labelled as such.

No paid API is ever required.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from .health import health_score
from .models import gini


def cosine(a: list[float], b: list[float]) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    dot = sum(a[i] * b[i] for i in range(n))
    na = math.sqrt(sum(x * x for x in a[:n])) or 1.0
    nb = math.sqrt(sum(x * x for x in b[:n])) or 1.0
    return dot / (na * nb)


def hhi(shares: list[float]) -> float:
    return sum(s * s for s in shares)


def scan_metagraph(meta: dict, copy_threshold: float = 0.995,
                   lazy_entropy_ratio: float = 0.98) -> dict:
    """meta: {netuid, validators:[{uid,stake,weights,dividend}],
              miners:[{uid,incentive}], source:str}"""
    validators = meta.get("validators", [])
    miners = meta.get("miners", [])
    findings: list[dict] = []

    # --- weight copying: pairwise cosine similarity -------------
    for i in range(len(validators)):
        for j in range(i + 1, len(validators)):
            sim = cosine(validators[i].get("weights", []),
                         validators[j].get("weights", []))
            if sim >= copy_threshold:
                wi = validators[i].get("weights", [])
                wj = validators[j].get("weights", [])
                support = min(sum(1 for x in wi if x > 0),
                              sum(1 for x in wj if x > 0))
                # Honest validators converging on the same few
                # earning miners also reach cosine ~1 when rows are
                # sparse; only call it high with a broad support set.
                findings.append({
                    "type": "weight_copying_suspect",
                    "severity": ("high" if sim >= 0.995
                                 and support >= 8 else "medium"),
                    "validators": [validators[i]["uid"],
                                   validators[j]["uid"]],
                    "cosine_similarity": round(sim, 4),
                    "min_weight_targets": support,
                    "note": "Near-identical rows can also mean "
                            "honest convergence on few earning "
                            "miners; corroborate with weight-set "
                            "timing and bonds before accusing.",
                })

    # --- lazy validators: near-uniform weights ------------------
    for v in validators:
        raw = [x for x in v.get("weights", []) if x > 0]
        total_w = sum(raw)
        if len(raw) < 8 or total_w <= 0:
            continue
        w = [x / total_w for x in raw]
        entropy = -sum(x * math.log(x) for x in w)
        max_entropy = math.log(len(w))
        if max_entropy and entropy / max_entropy >= lazy_entropy_ratio:
            findings.append({
                "type": "lazy_validator_suspect",
                "severity": "medium",
                "validator": v["uid"],
                "entropy_ratio": round(entropy / max_entropy, 4),
            })

    # --- validators holding a permit but setting no weights -----
    for v in validators:
        if not any(x > 0 for x in v.get("weights", [])):
            findings.append({
                "type": "validator_no_weights",
                "severity": "medium",
                "validator": v["uid"],
                "note": "Validator permit held but no weight row; "
                        "check last_update / commit-reveal state.",
            })

    # --- concentration ------------------------------------------
    total_stake = sum(v.get("stake", 0) for v in validators) or 1.0
    stake_shares = [v.get("stake", 0) / total_stake for v in validators]
    incentives = [m.get("incentive", 0) for m in miners]
    total_inc = sum(incentives) or 1.0
    inc_shares = [x / total_inc for x in incentives]
    concentration = {
        "stake_hhi": round(hhi(stake_shares), 4),
        "stake_gini": round(gini(stake_shares), 4),
        "top_validator_stake_share": round(max(stake_shares or [0]), 4),
        "incentive_hhi": round(hhi(inc_shares), 4),
        "incentive_gini": round(gini(incentives), 4),
        "top_miner_incentive_share": round(max(inc_shares or [0]), 4),
    }
    if concentration["top_validator_stake_share"] >= 0.25:
        findings.append({
            "type": "stake_concentration",
            "severity": "medium",
            "top_validator_stake_share":
                concentration["top_validator_stake_share"],
        })

    # --- sybil-like clusters: identical incentive buckets -------
    buckets: dict[float, list[int]] = {}
    for m in miners:
        key = round(m.get("incentive", 0), 6)
        if key > 0:
            buckets.setdefault(key, []).append(m["uid"])
    for key, uids in buckets.items():
        if len(uids) >= 5:
            findings.append({
                "type": "sybil_cluster_suspect",
                "severity": "low",
                "miner_uids": uids,
                "shared_incentive": key,
                "note": "Identical incentive is a weak signal; "
                        "corroborate with coldkey / IP data.",
            })

    result = {
        "netuid": meta.get("netuid"),
        "source": meta.get("source", "unknown"),
        "n_validators": len(validators),
        "n_miners": len(miners),
        "concentration": concentration,
        "findings": findings,
        "finding_count": len(findings),
    }
    result["health"] = health_score(result)
    return result


def load_snapshot(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text())
    data.setdefault("source", f"snapshot:{path}")
    return data


DEFAULT_NETWORK = "wss://entrypoint-finney.opentensor.ai:443"


def _as_float(value) -> float:
    """float() for plain numbers and SDK Balance objects (.amount)."""
    amount = getattr(value, "amount", None)
    return float(amount if amount is not None else value)


def fetch_live_metagraph(netuid: int,
                         network: str = DEFAULT_NETWORK) -> dict:
    """Live metagraph via optional bittensor SDK + free public RPC.

    Supports the current SDK (>=11: ``subnets.metagraph()`` +
    ``weights.weights()``; verified against bittensor 11.3.17) and
    the legacy SDK (``Subtensor.metagraph()`` with W/S/I/D tensors).
    Raises RuntimeError with setup instructions if the SDK is not
    installed; never requires an API key or a funded wallet.
    """
    try:
        import bittensor as bt  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "Live scan needs the optional SDK: pip install bittensor\n"
            "It connects to the free public Finney RPC endpoint; "
            "no API key or wallet is required for read-only scans. "
            "Alternatively export a JSON snapshot and use "
            "`redteam scan --snapshot file.json`."
        ) from exc
    subtensor = bt.Subtensor(network=network)
    validators, miners = [], []

    if hasattr(subtensor, "subnets"):  # SDK >= 11
        meta = subtensor.subnets.metagraph(netuid, commitments=False)
        if meta is None:
            raise RuntimeError(f"netuid {netuid} does not exist on "
                               f"{network}")
        rows = subtensor.weights.weights(netuid)
        n = len(meta.neurons)
        for neuron in meta.neurons:
            entry = {"uid": int(neuron.uid),
                     "stake": _as_float(neuron.total_stake),
                     "incentive": float(neuron.incentive),
                     "dividend": float(neuron.dividends)}
            if neuron.validator_permit:
                sparse = rows.get(int(neuron.uid), {})
                entry["weights"] = [float(sparse.get(i, 0.0))
                                    for i in range(n)]
                validators.append(entry)
            else:
                miners.append(entry)
        return {"netuid": netuid,
                "source": f"live:{network} block={meta.block}",
                "validators": validators, "miners": miners}

    meta = subtensor.metagraph(netuid)  # legacy SDK
    weights = meta.W.tolist() if hasattr(meta, "W") else []
    permits = getattr(meta, "validator_permit", None)
    for uid in range(len(meta.uids)):
        stake = _as_float(meta.S[uid])
        entry = {"uid": int(uid), "stake": stake,
                 "incentive": float(meta.I[uid]),
                 "dividend": float(meta.D[uid])}
        is_validator = (bool(permits[uid]) if permits is not None
                        else stake > 0)
        if is_validator and uid < len(weights):
            entry["weights"] = [float(x) for x in weights[uid]]
            validators.append(entry)
        else:
            miners.append(entry)
    return {"netuid": netuid, "source": f"live:{network}",
            "validators": validators, "miners": miners}
