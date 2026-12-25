"""Taoswap public API: free backup metagraph data source.

Verified 2026-12-26 against docs.taoswap.org: base URL
https://api.taoswap.org, no API key, no account, plain GET,
600 requests/minute per IP on the metagraph routes, fields stable
with 180 days' deprecation notice. Two calls rebuild everything
the scanner needs:

    GET /metagraph/{netuid}/          neurons: uid, is_validator,
                                      stake (alpha), incentive,
                                      dividends (fractions)
    GET /metagraph/{netuid}/weights/  voters[].entries[]:
                                      {uid, weight (raw u16),
                                       share (fraction of row)}

This is the fallback when the free public Finney RPC (or the
optional bittensor SDK) is unavailable, so a live scan still
works with zero installed dependencies. The scan result's
``source`` field always names the source actually used; fallback
results are labelled ``taoswap:... (RPC fallback: <error>)`` so
nobody mistakes backup data for a direct chain read. Snapshot
and synthetic-sample paths are unaffected.
"""
from __future__ import annotations

import json
import urllib.request

TAOSWAP_BASE = "https://api.taoswap.org"


def _get_json(url: str, timeout: float, opener) -> dict:
    request = urllib.request.Request(
        url, headers={"User-Agent": "subnet-redteam/0.2",
                      "Accept": "application/json"})
    with opener(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def parse_taoswap_metagraph(netuid: int, meta_payload: dict,
                            weights_payload: dict) -> dict:
    """Pure parser: Taoswap payloads -> scanner metagraph dict.
    Split from the HTTP fetch so tests run offline on fixtures."""
    neurons = meta_payload.get("neurons") or []
    if not neurons:
        raise RuntimeError(
            f"Taoswap returned no neurons for netuid {netuid} "
            "(subnet may not exist)")
    n = max(int(row["uid"]) for row in neurons) + 1
    weight_rows: dict[int, list[float]] = {}
    for voter in weights_payload.get("voters") or []:
        row = [0.0] * n
        for entry in voter.get("entries") or []:
            uid = int(entry["uid"])
            if 0 <= uid < n:
                row[uid] = float(entry.get("share", 0.0))
        weight_rows[int(voter["uid"])] = row

    validators, miners = [], []
    for neuron in neurons:
        uid = int(neuron["uid"])
        entry = {"uid": uid,
                 "stake": float(neuron.get("stake", 0.0)),
                 "incentive": float(neuron.get("incentive", 0.0)),
                 "dividend": float(neuron.get("dividends", 0.0))}
        if neuron.get("is_validator"):
            entry["weights"] = weight_rows.get(uid, [0.0] * n)
            validators.append(entry)
        else:
            miners.append(entry)
    subnet = meta_payload.get("subnet") or {}
    name = subnet.get("name") or ""
    return {"netuid": netuid,
            "source": f"taoswap:{TAOSWAP_BASE}/metagraph/{netuid}/"
                      + (f" ({name})" if name else ""),
            "validators": validators, "miners": miners}


def fetch_taoswap_metagraph(netuid: int, base_url: str = TAOSWAP_BASE,
                            timeout: float = 30.0,
                            opener=None) -> dict:
    """Live metagraph from the free Taoswap API (no key/account)."""
    opener = opener or urllib.request.urlopen
    base = base_url.rstrip("/")
    meta = _get_json(f"{base}/metagraph/{netuid}/", timeout, opener)
    weights = _get_json(f"{base}/metagraph/{netuid}/weights/",
                        timeout, opener)
    result = parse_taoswap_metagraph(netuid, meta, weights)
    result["source"] = result["source"].replace(TAOSWAP_BASE, base)
    return result


def fetch_live_with_fallback(netuid: int, network: str,
                             rpc_fetch, taoswap_fetch=None) -> dict:
    """RPC first (direct chain read), Taoswap on any RPC failure.

    ``rpc_fetch``/``taoswap_fetch`` are injected callables so the
    degradation path is unit-testable offline. If both fail, the
    raised error names both failures instead of hiding either.
    """
    taoswap_fetch = taoswap_fetch or fetch_taoswap_metagraph
    try:
        return rpc_fetch(netuid, network=network)
    except Exception as rpc_exc:
        try:
            result = taoswap_fetch(netuid)
        except Exception as tao_exc:
            raise RuntimeError(
                f"RPC failed ({rpc_exc}); Taoswap backup also "
                f"failed ({tao_exc}). Use --snapshot / --sample "
                "offline.") from tao_exc
        result["source"] += f" (RPC fallback: {rpc_exc})"
        return result
