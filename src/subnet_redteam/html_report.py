"""Single-file static HTML report: inline CSS + inline SVG bars.

One command turns a scan and/or attack simulation into a
shareable dashboard file -- no server, no JavaScript, no external
assets, so it opens offline and can be attached to a launch
review or a hackathon submission as-is. All dynamic values are
HTML-escaped; the data source label (live RPC / Taoswap backup /
snapshot / synthetic sample) is printed at the top so a reader
never mistakes sample data for chain data.
"""
from __future__ import annotations

import html

_CSS = """
body{font-family:system-ui,-apple-system,'Segoe UI',sans-serif;
 margin:2rem auto;max-width:880px;padding:0 1rem;color:#1a1d21;
 background:#f7f8fa}
h1{font-size:1.5rem;margin-bottom:.2rem}h2{margin-top:2rem}
.card{background:#fff;border:1px solid #e2e5ea;border-radius:12px;
 padding:1rem 1.25rem;margin:1rem 0}
.score{font-size:3rem;font-weight:700;line-height:1}
.grade{display:inline-block;padding:.1rem .6rem;border-radius:999px;
 background:#e8f5e9;color:#1b5e20;font-weight:600}
table{border-collapse:collapse;width:100%}
td,th{padding:.35rem .5rem;border-bottom:1px solid #eceef1;
 text-align:left;font-size:.92rem}
.sev-high{color:#b71c1c;font-weight:700}
.sev-medium{color:#e65100;font-weight:600}
.sev-low{color:#616161}
.source{color:#555;font-size:.9rem;word-break:break-all}
.bar-row{display:flex;align-items:center;gap:.6rem;margin:.3rem 0}
.bar-label{width:190px;font-size:.9rem;text-align:right}
.bar-track{flex:1;background:#eceef1;border-radius:6px;height:16px}
.bar-fill{height:16px;border-radius:6px;background:#3949ab}
.bar-fill.bad{background:#c62828}.bar-fill.warn{background:#ef6c00}
.bar-fill.good{background:#2e7d32}
.bar-val{width:90px;font-size:.9rem}
footer{color:#777;font-size:.82rem;margin-top:2rem}
"""


def _esc(value) -> str:
    return html.escape(str(value), quote=True)


def _bar(label: str, fraction: float, value_text: str,
         css_class: str = "") -> str:
    width = max(0.0, min(1.0, fraction)) * 100
    return (f'<div class="bar-row"><div class="bar-label">'
            f'{_esc(label)}</div><div class="bar-track">'
            f'<div class="bar-fill {css_class}" '
            f'style="width:{width:.1f}%"></div></div>'
            f'<div class="bar-val">{_esc(value_text)}</div></div>')


def _health_section(scan: dict) -> str:
    health = scan.get("health")
    if not health:
        return ""
    rows = []
    for name, comp in health["components"].items():
        score = comp["score"]
        cls = "good" if score >= 70 else "warn" if score >= 40 else "bad"
        rows.append(_bar(f"{name} ({comp['weight']:.0%})",
                         score / 100.0, f"{score:.0f}/100", cls))
    return f"""
<div class="card"><h2>Subnet health score</h2>
<div class="score">{health['score']:.0f}<small>/100</small>
 <span class="grade">grade {_esc(health['grade'])}</span></div>
{''.join(rows)}
<p class="source">{_esc(health['note'])} Component weights:
concentration 30%, weight copying 25%, lazy validators 15%,
sybil clusters 15%, participation/entropy 15%.</p></div>"""


def _scan_section(scan: dict) -> str:
    conc = scan["concentration"]
    finding_rows = []
    for f in scan["findings"]:
        detail = ", ".join(f"{k}={v}" for k, v in f.items()
                           if k not in ("type", "severity"))
        finding_rows.append(
            f'<tr><td class="sev-{_esc(f["severity"])}">'
            f'{_esc(f["severity"].upper())}</td>'
            f'<td>{_esc(f["type"])}</td><td>{_esc(detail)}</td></tr>')
    findings_html = (
        "<table><tr><th>Severity</th><th>Finding</th>"
        "<th>Detail</th></tr>" + "".join(finding_rows) + "</table>"
        if finding_rows else
        "<p>No anomalies above threshold.</p>")
    return f"""
<div class="card"><h2>Metagraph scan - netuid {_esc(scan['netuid'])}</h2>
<p class="source">source: {_esc(scan['source'])}</p>
<p>validators: {scan['n_validators']} &middot; miners:
{scan['n_miners']} &middot; findings: {scan['finding_count']}</p>
{_bar('stake HHI', conc['stake_hhi'], f"{conc['stake_hhi']:.3f}")}
{_bar('incentive HHI', conc['incentive_hhi'],
      f"{conc['incentive_hhi']:.3f}")}
{_bar('top validator stake', conc['top_validator_stake_share'],
      f"{conc['top_validator_stake_share']:.1%}")}
{_bar('top miner incentive', conc['top_miner_incentive_share'],
      f"{conc['top_miner_incentive_share']:.1%}")}
<h3>Findings</h3>{findings_html}</div>"""


def _attacks_section(results: list[dict],
                     kappa_sweep: dict | None) -> str:
    bars = "".join(
        _bar(r["attack"], r["attacker_emission_share"],
             f"{r['attacker_emission_share']:.1%}",
             "bad" if r["attacker_emission_share"] >= 0.10
             else "warn")
        for r in sorted(results,
                        key=lambda r: -r["attacker_emission_share"]))
    notes = "".join(f"<li><b>{_esc(r['attack'])}</b>: "
                    f"{_esc(r['note'])}</li>" for r in results)
    sweep_html = ""
    if kappa_sweep:
        head = "".join(f"<th>{_esc(k)}</th>"
                       for k in next(iter(kappa_sweep.values())))
        body = "".join(
            "<tr><td>" + _esc(kappa) + "</td>" + "".join(
                f"<td>{v:.1%}</td>" for v in res.values()) + "</tr>"
            for kappa, res in kappa_sweep.items())
        sweep_html = (f"<h3>Kappa sweep (attacker share)</h3>"
                      f"<table><tr><th>kappa</th>{head}</tr>"
                      f"{body}</table>")
    return f"""
<div class="card"><h2>Attack simulation - emission captured</h2>
{bars}<ul>{notes}</ul>{sweep_html}</div>"""


def render_html_report(scan: dict | None = None,
                       attacks: list[dict] | None = None,
                       kappa_sweep: dict | None = None,
                       title: str = "Subnet Red-Team Report") -> str:
    """Build the full single-file HTML document. At least one of
    ``scan`` / ``attacks`` is required."""
    if scan is None and not attacks:
        raise ValueError("render_html_report needs a scan and/or "
                         "attack results")
    sections = []
    if scan is not None:
        sections.append(_health_section(scan))
        sections.append(_scan_section(scan))
    if attacks:
        sections.append(_attacks_section(attacks, kappa_sweep))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title><style>{_CSS}</style></head>
<body><h1>{_esc(title)}</h1>
<p class="source">Generated by subnet-redteam: adversarial
simulation + metagraph anomaly scanning. Findings are suspects
from one snapshot, not verdicts.</p>
{''.join(sections)}
<footer>Zero-dependency static report. Health score formula and
limitations: see the project README.</footer>
</body></html>
"""
