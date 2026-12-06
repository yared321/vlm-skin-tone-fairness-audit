#!/usr/bin/env python3
"""
Sensitivity analysis for GPT-6 Astra.

The primary Astra unit combines 200 lesions from the earlier, unlogged pilot run with 260 lesions from the logged
December 2026 re-run. This script re-analyses Astra on each part separately:
  logged260  the 260 lesions with logged settings (the check a reviewer asked for)
  pilot200   the 200 pilot lesions (for comparison)
using the same per-tone, worst-group, equivalence, chi-square and AUROC analyses as the main results. Each subset
gets its own stratified bootstrap (tone x diagnosis, B = 2,000, fixed seed). The subsets contain different lesions,
so differences between them mix any run effect with case mix; within each subset, comparisons across tone groups
are valid.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_pilot import OUT, load_preds, load_truth  # noqa: E402
from phase2_reanalysis import SEEDS, add_benign_group, analyse, boot_weights, ci  # noqa: E402
import new_runs_analysis as nra  # noqa: E402

ASTRA = "GPT-6 Astra · effort medium · 200 pilot + 260 new"
SEED_LOGGED = 20261206
CONDS = ["derm_only", "derm_plus_clin"]


def main():
    from sklearn.metrics import roc_auc_score
    truth = add_benign_group(load_truth())
    old, _ = load_preds(truth)
    units = nra.build_units(nra.load_runs(), truth, old)
    pilot_ids = old[("GPT-6 Astra", "derm_only")].index
    ordered = truth.sort_values("order").index
    sets = {"logged260": ordered[~ordered.isin(pilot_ids)], "pilot200": ordered[ordered.isin(pilot_ids)]}
    seeds = {"logged260": SEED_LOGGED, "pilot200": SEEDS["astra200"]}
    assert len(sets["logged260"]) == 260 and len(sets["pilot200"]) == 200

    acc = {k: [] for k in ["per_tone", "worst_group", "tost", "significance", "mdd", "auroc"]}
    for s, ids in sets.items():
        W = boot_weights(truth.loc[ids, "stratum"].to_numpy(), seeds[s])
        y = truth.loc[ids, "y"].to_numpy()
        for cond in CONDS:
            d = units[(ASTRA, cond)]
            dd = d.loc[ids].join(truth.loc[ids, ["y", "dx_group", "ben_group", "skin_tone_class"]])
            out, wg, tost, sig, mdd = analyse("GPT-6 Astra", cond, s, dd, W)
            acc["per_tone"] += out["per_tone"]
            acc["worst_group"] += wg; acc["tost"] += tost; acc["significance"] += sig; acc["mdd"] += mdd
            score = dd.p_mal.to_numpy()
            a, lo, hi = ci(np.array([roc_auc_score(y, score, sample_weight=w) for w in W]))
            acc["auroc"].append({"model": "GPT-6 Astra", "condition": cond, "lesion_set": s,
                                 "auroc": roc_auc_score(y, score), "boot_median": a, "ci95_lo": lo, "ci95_hi": hi})
    tables = {k: pd.DataFrame(v) for k, v in acc.items()}
    tables["pairs"] = pd.concat([nra.classify(t, m).assign(lesion_set=s)
                                 for s, t in tables["tost"].groupby("lesion_set", sort=False) for m in (0.10, 0.05)])
    for k, df in tables.items():
        df.to_csv(OUT / f"astra_subsets_{k}.csv", index=False)
    print(f"wrote astra_subsets tables to {OUT}")


if __name__ == "__main__":
    main()
