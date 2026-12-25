"""Command-line interface: `redteam simulate | scan | sample`.

Zero required dependencies. Examples:

    redteam simulate                      # all four attacks
    redteam simulate --kappa-sweep        # + designer's knob sweep
    redteam simulate --json --out report.json
    redteam scan --sample                 # bundled synthetic sample
    redteam scan --snapshot meta.json     # your exported metagraph
    redteam scan --netuid 1               # live RPC, Taoswap backup
    redteam scan --sample --html r.html   # single-file HTML report
    redteam report --sample --html r.html # attacks + scan, one file
    redteam sample --out sample.json      # write the sample snapshot
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .attacks import run_all_attacks, sweep_kappa
from .html_report import render_html_report
from .report import (attacks_to_markdown, render_attack_table,
                     render_scan_report)
from .sample import sample_metagraph
from .scan import (DEFAULT_NETWORK, fetch_live_metagraph,
                   load_snapshot, scan_metagraph)
from .taoswap import fetch_live_with_fallback, fetch_taoswap_metagraph


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="redteam",
        description="Red-team Bittensor subnet incentive mechanisms "
                    "before attackers do.")
    sub = parser.add_subparsers(dest="command", required=True)

    sim = sub.add_parser("simulate", help="run adversarial agent attacks")
    sim.add_argument("--miners", type=int, default=64)
    sim.add_argument("--validators", type=int, default=16)
    sim.add_argument("--seed", type=int, default=42)
    sim.add_argument("--kappa-sweep", action="store_true",
                     help="sweep consensus quantile kappa")
    sim.add_argument("--json", action="store_true")
    sim.add_argument("--markdown", action="store_true")
    sim.add_argument("--html", type=str, default=None, metavar="PATH",
                     help="also write a single-file HTML report")
    sim.add_argument("--out", type=str, default=None)
    sim.add_argument("--fail-above", type=float, default=None,
                     metavar="SHARE",
                     help="exit 3 if any attack captures more than "
                          "SHARE of emission (CI launch gate, "
                          "e.g. 0.10)")

    scan = sub.add_parser("scan", help="scan a metagraph for anomalies")
    src = scan.add_mutually_exclusive_group(required=True)
    src.add_argument("--sample", action="store_true",
                     help="bundled synthetic sample (labelled)")
    src.add_argument("--snapshot", type=str,
                     help="JSON metagraph snapshot path")
    src.add_argument("--netuid", type=int,
                     help="live scan via free public RPC (bittensor SDK)")
    scan.add_argument("--copy-threshold", type=float, default=0.995,
                      help="cosine similarity flag threshold "
                           "(honest validators naturally reach ~0.99)")
    scan.add_argument("--json", action="store_true")
    scan.add_argument("--html", type=str, default=None, metavar="PATH",
                      help="also write a single-file HTML report "
                           "(health score + findings)")
    scan.add_argument("--out", type=str, default=None)
    scan.add_argument("--source", choices=["auto", "rpc", "taoswap"],
                      default="auto",
                      help="live data source: auto = free public "
                           "RPC with Taoswap public-API fallback "
                           "(default), rpc = RPC only, taoswap = "
                           "Taoswap only (no SDK needed)")
    scan.add_argument("--network", type=str, default=DEFAULT_NETWORK,
                      help="free public RPC endpoint for live scans")
    scan.add_argument("--fail-on", choices=["low", "medium", "high"],
                      default=None,
                      help="exit 3 if any finding is at least this "
                           "severe (CI / monitoring gate)")

    report = sub.add_parser(
        "report", help="attacks + scan in one HTML dashboard")
    rsrc = report.add_mutually_exclusive_group(required=True)
    rsrc.add_argument("--sample", action="store_true")
    rsrc.add_argument("--snapshot", type=str)
    rsrc.add_argument("--netuid", type=int)
    report.add_argument("--html", type=str, default="redteam-report.html",
                        metavar="PATH")
    report.add_argument("--source", choices=["auto", "rpc", "taoswap"],
                        default="auto")
    report.add_argument("--network", type=str, default=DEFAULT_NETWORK)
    report.add_argument("--seed", type=int, default=42)

    sample = sub.add_parser("sample", help="write sample snapshot JSON")
    sample.add_argument("--out", type=str, default="sample-metagraph.json")

    args = parser.parse_args(argv)

    if args.command == "simulate":
        results = run_all_attacks(seed=args.seed,
                                  n_miners=args.miners,
                                  n_validators=args.validators)
        sweep = sweep_kappa(seed=args.seed) if args.kappa_sweep else None
        if args.json:
            payload = {"attacks": results, "kappa_sweep": sweep}
            text = json.dumps(payload, indent=2)
        elif args.markdown:
            text = attacks_to_markdown(results, sweep)
        else:
            text = render_attack_table(results)
            if sweep:
                text += "\n\nKappa sweep (attacker share):\n"
                for kappa, res in sweep.items():
                    text += f"  kappa={kappa}: " + ", ".join(
                        f"{k} {v:.1%}" for k, v in res.items()) + "\n"
        _emit(text, args.out)
        if args.html:
            Path(args.html).write_text(render_html_report(
                attacks=results, kappa_sweep=sweep))
            print(f"Wrote {args.html}")
        if args.fail_above is not None:
            worst = max(r["attacker_emission_share"] for r in results)
            if worst > args.fail_above:
                print(f"FAIL: worst attack captures {worst:.1%} "
                      f"> --fail-above {args.fail_above:.1%}",
                      file=sys.stderr)
                return 3
        return 0

    if args.command == "scan":
        try:
            meta = _load_meta(args)
        except Exception as exc:  # SDK / RPC / API: no traceback
            print(f"Live scan failed: {exc}\n"
                  "Check the endpoint with --network, try "
                  "--source taoswap, or use --sample / "
                  "--snapshot offline.", file=sys.stderr)
            return 2
        result = scan_metagraph(meta, copy_threshold=args.copy_threshold)
        _emit(json.dumps(result, indent=2) if args.json
              else render_scan_report(result), args.out)
        if args.html:
            Path(args.html).write_text(
                render_html_report(scan=result))
            print(f"Wrote {args.html}")
        if args.fail_on:
            rank = {"low": 1, "medium": 2, "high": 3}
            if any(rank[f["severity"]] >= rank[args.fail_on]
                   for f in result["findings"]):
                print(f"FAIL: finding at or above {args.fail_on} "
                      "severity", file=sys.stderr)
                return 3
        return 0

    if args.command == "report":
        try:
            meta = _load_meta(args)
        except Exception as exc:
            print(f"Live scan failed: {exc}", file=sys.stderr)
            return 2
        result = scan_metagraph(meta)
        results = run_all_attacks(seed=args.seed)
        sweep = sweep_kappa(seed=args.seed)
        Path(args.html).write_text(render_html_report(
            scan=result, attacks=results, kappa_sweep=sweep))
        print(render_scan_report(result))
        print(f"Wrote {args.html} (health "
              f"{result['health']['score']}/100 grade "
              f"{result['health']['grade']}, source: "
              f"{result['source']})")
        return 0

    if args.command == "sample":
        Path(args.out).write_text(json.dumps(sample_metagraph(), indent=2))
        print(f"Wrote synthetic sample snapshot to {args.out} "
              "(labelled source=synthetic-sample; not real chain data).")
        return 0

    return 1


def _load_meta(args) -> dict:
    """Sample / snapshot / live (RPC, Taoswap, or auto-fallback)."""
    if args.sample:
        return sample_metagraph()
    if args.snapshot:
        return load_snapshot(args.snapshot)
    if args.source == "taoswap":
        return fetch_taoswap_metagraph(args.netuid)
    if args.source == "rpc":
        return fetch_live_metagraph(args.netuid,
                                    network=args.network)
    return fetch_live_with_fallback(args.netuid, args.network,
                                    fetch_live_metagraph)


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text if text.endswith("\n") else text + "\n")
        print(f"Wrote {out}")
    else:
        print(text)


if __name__ == "__main__":
    raise SystemExit(main())
