"""Human-readable report rendering (terminal + Markdown)."""
from __future__ import annotations


def render_attack_table(results: list[dict]) -> str:
    lines = [
        "Subnet Red-Team: attack simulation results",
        "=" * 72,
        f"{'attack':<18}{'attacker share':>16}{'gini before':>14}"
        f"{'gini after':>12}",
        "-" * 72,
    ]
    for r in results:
        lines.append(
            f"{r['attack']:<18}{r['attacker_emission_share']:>15.1%} "
            f"{r['incentive_gini_before']:>13.3f} "
            f"{r['incentive_gini_after']:>11.3f}")
        lines.append(f"  note: {r['note']}")
    lines.append("=" * 72)
    lines.append("Share = fraction of total emission (miner incentive "
                 "+ validator dividend) captured by the attacker.")
    return "\n".join(lines)


def render_scan_report(scan: dict) -> str:
    c = scan["concentration"]
    lines = [
        f"Metagraph anomaly scan - netuid {scan['netuid']} "
        f"(source: {scan['source']})",
        "=" * 72,
        f"validators: {scan['n_validators']}  miners: {scan['n_miners']}",
        (f"health score: {scan['health']['score']}/100 "
         f"(grade {scan['health']['grade']}) - " + ", ".join(
             f"{k} {v['score']:.0f}"
             for k, v in scan["health"]["components"].items()))
        if scan.get("health") else "health score: n/a",
        f"stake HHI {c['stake_hhi']}  stake Gini {c['stake_gini']}  "
        f"top validator {c['top_validator_stake_share']:.1%}",
        f"incentive HHI {c['incentive_hhi']}  incentive Gini "
        f"{c['incentive_gini']}  top miner "
        f"{c['top_miner_incentive_share']:.1%}",
        "-" * 72,
    ]
    if not scan["findings"]:
        lines.append("No anomalies above threshold. Clean subnet "
                     "(or thresholds too strict - try --copy-threshold).")
    for f in scan["findings"]:
        lines.append(f"[{f['severity'].upper()}] {f['type']}: "
                     + ", ".join(f"{k}={v}" for k, v in f.items()
                                 if k not in ("type", "severity")))
    return "\n".join(lines)


def attacks_to_markdown(results: list[dict], kappa_sweep: dict | None = None) -> str:
    lines = ["# Subnet Red-Team Report", "",
             "| Attack | Attacker emission share | Gini before | Gini after |",
             "|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['attack']} | "
                     f"{r['attacker_emission_share']:.1%} | "
                     f"{r['incentive_gini_before']:.3f} | "
                     f"{r['incentive_gini_after']:.3f} |")
    if kappa_sweep:
        lines += ["", "## Kappa sweep (attacker share by consensus quantile)",
                  "", "| kappa | " + " | ".join(
                      next(iter(kappa_sweep.values())).keys()) + " |",
                  "|---|" + "---|" * len(next(iter(kappa_sweep.values())))]
        for kappa, res in kappa_sweep.items():
            lines.append(f"| {kappa} | " + " | ".join(
                f"{v:.1%}" for v in res.values()) + " |")
        lines += ["", "Pick the kappa that minimises the worst-case "
                      "attacker share for your subnet's stake distribution."]
    return "\n".join(lines) + "\n"
