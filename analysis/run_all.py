#!/usr/bin/env python3
"""Regenerate every table and figure of the audit from raw model outputs.

    python analysis/run_all.py

No API calls. All randomness is seeded inside each step. Outputs go to analysis/outputs/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_pilot  # noqa: E402  Phase 1: pilot verification
import phase2_reanalysis  # noqa: E402  Phase 2: fairness reanalysis
import astra_logged_check  # noqa: E402  Astra on logged vs pilot lesions
import original_f1_test  # noqa: E402  original study's F1 bootstrap test, re-implemented
import paper_tables  # noqa: E402  manuscript tables
import new_runs_analysis  # noqa: E402  Dec 2026 re-runs (analysis/runs/)
import figures  # noqa: E402  manuscript figures (paper/figures/)

if __name__ == "__main__":
    verify_pilot.main()
    phase2_reanalysis.main()
    new_runs_analysis.main()
    astra_logged_check.main()
    original_f1_test.main()
    paper_tables.main()
    figures.main()
