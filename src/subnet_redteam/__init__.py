"""Subnet Red-Team Toolkit.

Adversarial simulation + anomaly scanning for Bittensor subnet
incentive mechanisms. Zero required dependencies.
"""
from .attacks import ALL_ATTACKS, run_all_attacks, sweep_kappa
from .health import health_score
from .html_report import render_html_report
from .models import Subnet, make_subnet, run_consensus
from .scan import scan_metagraph
from .taoswap import fetch_taoswap_metagraph

__version__ = "0.2.0"
__all__ = ["ALL_ATTACKS", "run_all_attacks", "sweep_kappa",
           "Subnet", "make_subnet", "run_consensus", "scan_metagraph",
           "health_score", "render_html_report",
           "fetch_taoswap_metagraph", "__version__"]
