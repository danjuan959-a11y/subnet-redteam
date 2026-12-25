# Contributing

New attack agents and detectors are the highest-value contribution.

1. Attack: add a function in `src/subnet_redteam/attacks.py`,
   register it in `ALL_ATTACKS`, and add a test asserting its
   emission share is in (0, 0.5) at seed 42.
2. Detector: add it to `scan_metagraph` in `scan.py` with a
   severity and a corroboration note. Weak signals must say so —
   this tool flags suspects, it does not accuse people.
3. Run `PYTHONPATH=src python3 tests/test_redteam.py` (no pytest
   needed) and keep the zero-required-dependencies rule: the
   bittensor SDK stays optional, live-only.
