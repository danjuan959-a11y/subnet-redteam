"""Tests: run with `PYTHONPATH=src python3 -m pytest tests/ -q`
or plain `PYTHONPATH=src python3 tests/test_redteam.py`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from subnet_redteam.attacks import ALL_ATTACKS, run_all_attacks, sweep_kappa
from subnet_redteam.models import gini, honest_weights, make_subnet, run_consensus
import random

from subnet_redteam.health import WEIGHTS, health_score
from subnet_redteam.html_report import render_html_report
from subnet_redteam.sample import sample_metagraph
from subnet_redteam.scan import cosine, scan_metagraph
from subnet_redteam.taoswap import (fetch_live_with_fallback,
                                    parse_taoswap_metagraph)


def test_consensus_normalizes():
    subnet = make_subnet(seed=1)
    honest_weights(subnet, rng=random.Random(1))
    run_consensus(subnet)
    assert abs(sum(m.incentive for m in subnet.miners) - 1.0) < 1e-6
    assert abs(sum(v.dividend for v in subnet.validators) - 1.0) < 1e-6


def test_all_attacks_capture_emission():
    results = run_all_attacks(seed=42)
    assert {r["attack"] for r in results} == set(ALL_ATTACKS)
    for r in results:
        assert 0.0 < r["attacker_emission_share"] < 0.5, r


def test_collusion_is_worst_attack():
    results = {r["attack"]: r for r in run_all_attacks(seed=42)}
    worst = max(results.values(),
                key=lambda r: r["attacker_emission_share"])
    assert worst["attack"] == "collusion_ring"


def test_kappa_sweep_shape():
    sweep = sweep_kappa(kappas=(0.4, 0.6), seed=42)
    assert set(sweep) == {"0.4", "0.6"}
    for res in sweep.values():
        assert set(res) == set(ALL_ATTACKS)


def test_scan_finds_planted_anomalies():
    result = scan_metagraph(sample_metagraph())
    types = {f["type"] for f in result["findings"]}
    assert "weight_copying_suspect" in types
    assert "lazy_validator_suspect" in types
    assert "sybil_cluster_suspect" in types
    high = [f for f in result["findings"] if f["severity"] == "high"]
    assert any(f.get("validators") == [0, 11] for f in high)


def test_cosine_and_gini():
    assert abs(cosine([1, 0], [1, 0]) - 1.0) < 1e-9
    assert cosine([1, 0], [0, 1]) == 0.0
    assert gini([1, 1, 1]) == 0.0
    assert gini([0, 0, 10]) > 0.6


def test_sparse_convergence_is_not_high_severity():
    meta = {"netuid": 9, "source": "test",
            "validators": [
                {"uid": 0, "stake": 10, "weights": [0.9, 0.1]},
                {"uid": 1, "stake": 10, "weights": [0.9, 0.1]},
                {"uid": 2, "stake": 10, "weights": []}],
            "miners": [{"uid": 3, "incentive": 1.0}]}
    result = scan_metagraph(meta)
    copy = [f for f in result["findings"]
            if f["type"] == "weight_copying_suspect"]
    assert copy and copy[0]["severity"] == "medium", copy
    assert any(f["type"] == "validator_no_weights"
               and f["validator"] == 2 for f in result["findings"])


def test_health_score_bounds_and_components():
    result = scan_metagraph(sample_metagraph())
    health = result["health"]
    assert 0.0 <= health["score"] <= 100.0
    assert health["grade"] in "ABCDF"
    assert set(health["components"]) == set(WEIGHTS)
    assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9
    for comp in health["components"].values():
        assert 0.0 <= comp["score"] <= 100.0
        assert "inputs" in comp  # auditable, not a black box
    # Planted anomalies must drag the sample below a clean subnet.
    clean = {"netuid": 1, "source": "test",
             "validators": [
                 {"uid": i, "stake": 100,
                  "weights": [1.0 if j == i else 0.05
                              for j in range(16)]}
                 for i in range(8)],
             "miners": [{"uid": 100 + i, "incentive": 0.01 * (i + 1)}
                        for i in range(16)]}
    clean_health = scan_metagraph(clean)["health"]
    assert clean_health["score"] > health["score"], (
        clean_health, health)
    # Pure function: recomputing from the scan dict is stable.
    assert health_score(result)["score"] == health["score"]


def test_html_report_single_file():
    scan = scan_metagraph(sample_metagraph())
    attacks = run_all_attacks(seed=42)
    page = render_html_report(scan=scan, attacks=attacks,
                              kappa_sweep=sweep_kappa(seed=42))
    assert page.startswith("<!DOCTYPE html>")
    assert "health score" in page.lower()
    assert str(scan["health"]["score"]).split(".")[0] in page
    assert "collusion_ring" in page
    assert "weight_copying_suspect" in page
    assert "synthetic" in page  # source label never hidden
    # No external assets: fully offline single file.
    assert "http://" not in page and "https://" not in page
    assert "<script" not in page
    # Escaping: hostile source strings cannot inject markup.
    evil = dict(scan, source="<script>alert(1)</script>")
    assert "<script>alert" not in render_html_report(scan=evil)


def _taoswap_fixture():
    meta = {"subnet": {"id": 7, "name": "FixtureNet"},
            "neurons": [
                {"uid": 0, "is_validator": True, "stake": 500.0,
                 "incentive": 0.0, "dividends": 0.6},
                {"uid": 1, "is_validator": True, "stake": 300.0,
                 "incentive": 0.0, "dividends": 0.4},
                {"uid": 2, "is_validator": False, "stake": 1.0,
                 "incentive": 0.7, "dividends": 0.0},
                {"uid": 3, "is_validator": False, "stake": 1.0,
                 "incentive": 0.3, "dividends": 0.0}]}
    weights = {"voters": [
        {"uid": 0, "entries": [{"uid": 2, "weight": 65535,
                                "share": 0.8},
                               {"uid": 3, "weight": 16384,
                                "share": 0.2}]},
        {"uid": 1, "entries": [{"uid": 2, "weight": 65535,
                                "share": 0.8},
                               {"uid": 3, "weight": 16384,
                                "share": 0.2}]}]}
    return meta, weights


def test_taoswap_parse_and_scan():
    meta, weights = _taoswap_fixture()
    parsed = parse_taoswap_metagraph(7, meta, weights)
    assert parsed["source"].startswith("taoswap:")
    assert "FixtureNet" in parsed["source"]
    assert len(parsed["validators"]) == 2
    assert len(parsed["miners"]) == 2
    assert parsed["validators"][0]["weights"] == [0.0, 0.0, 0.8, 0.2]
    result = scan_metagraph(parsed)
    assert result["n_validators"] == 2
    assert "health" in result


def test_rpc_fallback_to_taoswap():
    def rpc_down(netuid, network=None):
        raise RuntimeError("RPC unreachable")

    def tao_ok(netuid):
        meta, weights = _taoswap_fixture()
        return parse_taoswap_metagraph(netuid, meta, weights)

    result = fetch_live_with_fallback(7, "wss://example.invalid",
                                      rpc_down, tao_ok)
    assert result["source"].startswith("taoswap:")
    assert "RPC fallback" in result["source"]

    def tao_down(netuid):
        raise RuntimeError("API 503")

    try:
        fetch_live_with_fallback(7, "wss://example.invalid",
                                 rpc_down, tao_down)
    except RuntimeError as exc:
        assert "RPC failed" in str(exc) and "503" in str(exc)
    else:
        raise AssertionError("both sources down must raise")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")
