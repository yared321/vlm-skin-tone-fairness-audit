#!/usr/bin/env python3
"""
Re-implementation of the original study's fairness test, applied to every run.

Frederickson, Adunyah & Wang (2026), Methods: "pairwise comparisons were performed using bootstrap resampling
distributions. Two-sided p-values were derived from the empirical distributions of F1 score differences and were
adjusted using the Benjamini-Hochberg procedure." Their code for this test is NOT in their repository, and the
paper does not give the number of resamples, the resampling unit or the p-value formula. Our assumptions:

  * positive class = malignant; F1 = 2TP / (2TP + FP + FN)
  * lesions resampled with replacement independently within each tone group (B = 10,000, fixed seed);
    the same resample indices are reused for every model/run, so results are comparable across units
  * p (primary, "percentile") = 2 * min(P*(d <= 0), P*(d >= 0)), capped at 1, where d = F1_a - F1_b
  * p (sensitivity check, "centred") = P*(|d - mean(d)| >= |d_hat|)  (bootstrap null by recentring)
  * BH adjustment over the 10 tone pairs within each model x imaging condition (also reported: BH over the
    20 pairs of both conditions)
  * the same test is also run on sensitivity, which the original study did not do

Validation: the original study's per-lesion predictions are not public, but its Table 2 gives recall and
specificity per tone group, from which the confusion matrices can be rebuilt exactly (n malignant/benign per
group from MILK10k). Applying the test to those matrices should reproduce "no significant difference after
adjustment" if our reconstruction is faithful.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_pilot import OUT, TONES, load_preds, load_truth, to_md  # noqa: E402
from phase2_reanalysis import add_benign_group  # noqa: E402
import new_runs_analysis as nra  # noqa: E402

B = 10_000
SEED = 20261205
CONDS = ["derm_only", "derm_plus_clin"]
# Original study, Table 2 (malignancy discrimination), recall and specificity by tone group 1-5.
PUBLISHED = {"derm_only": {"recall": [0.789, 0.833, 0.396, 0.375, 0.479],
                           "specificity": [0.519, 0.477, 0.682, 0.455, 0.636]},
             "derm_plus_clin": {"recall": [0.737, 0.729, 0.500, 0.458, 0.521],
                                "specificity": [0.722, 0.591, 0.659, 0.591, 0.591]}}


def bh(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float)
    n = len(p)
    o = np.argsort(p)
    adj = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    out = np.empty(n)
    out[o] = np.minimum(adj, 1)
    return out


def resample_indices(truth: pd.DataFrame) -> dict:
    """Per tone group: (lesion ids in fixed order, B x n index matrix)."""
    rng = np.random.default_rng(SEED)
    res = {}
    for t in TONES:
        ids = truth.index[truth.skin_tone_class == t].sort_values()
        res[t] = (ids, rng.integers(0, len(ids), size=(B, len(ids))))
    return res


def metric(y, p, which):
    tp = (y & p).sum(-1); fp = (~y & p).sum(-1); fn = (y & ~p).sum(-1)
    if which == "F1":
        return np.divide(2 * tp, 2 * tp + fp + fn, out=np.zeros(np.shape(tp), float), where=(2 * tp + fp + fn) > 0)
    return tp / (tp + fn)


def test_unit(groups: dict) -> list:
    """groups: tone -> (y bool array, pred bool array, B x n index matrix). Returns pair rows (unadjusted)."""
    rows = []
    for which in ["F1", "sensitivity"]:
        est = {t: metric(y, p, which) for t, (y, p, _) in groups.items()}
        boot = {t: metric(y[ix], p[ix], which) for t, (y, p, ix) in groups.items()}
        for i, a in enumerate(TONES):
            for b in TONES[i + 1:]:
                d_hat = est[a] - est[b]
                d = boot[a] - boot[b]
                p_pct = min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean()))
                p_cen = (np.abs(d - d.mean()) >= abs(d_hat) - 1e-12).mean()
                rows.append({"metric": which, "tone_a": a, "tone_b": b, "est_a": est[a], "est_b": est[b],
                             "diff": d_hat, "ci95_lo": np.quantile(d, 0.025), "ci95_hi": np.quantile(d, 0.975),
                             "p_percentile": p_pct, "p_centred": p_cen})
    return rows


def published_groups(truth, idx, cond):
    """Rebuild per-lesion y/pred vectors from the published recall/specificity (order within group is arbitrary)."""
    g = {}
    for k, t in enumerate(TONES):
        ids, ix = idx[t]
        y = truth.loc[ids, "y"].to_numpy().astype(bool)
        n1, n0 = y.sum(), (~y).sum()
        tp = int(round(PUBLISHED[cond]["recall"][k] * n1))
        tn = int(round(PUBLISHED[cond]["specificity"][k] * n0))
        pred = np.zeros(len(y), bool)
        pred[np.flatnonzero(y)[:tp]] = True
        pred[np.flatnonzero(~y)[: n0 - tn]] = True
        g[t] = (y, pred, ix)
    return g


def main():
    truth = add_benign_group(load_truth())
    idx = resample_indices(truth)
    old, _ = load_preds(truth)
    units = nra.build_units(nra.load_runs(), truth, old)
    for (m, c), d in old.items():  # the earlier Group 2 pilot run (Astra there covers 200 lesions only)
        if len(d) == 460:
            units[(f"Pilot run · {m}", c)] = d

    rows = []
    for cond in CONDS:
        for r in test_unit(published_groups(truth, idx, cond)):
            rows.append({"unit": "Published (rebuilt from original Table 2)", "condition": cond, **r})
    for (name, cond), d in units.items():
        g = {}
        for t in TONES:
            ids, ix = idx[t]
            g[t] = (truth.loc[ids, "y"].to_numpy().astype(bool), d.loc[ids, "pred"].to_numpy().astype(bool), ix)
        for r in test_unit(g):
            rows.append({"unit": name, "condition": cond, **r})
    df = pd.DataFrame(rows)
    for col in ["p_percentile", "p_centred"]:
        df[col + "_bh10"] = df.groupby(["unit", "condition", "metric"])[col].transform(bh)
        df[col + "_bh20"] = df.groupby(["unit", "metric"])[col].transform(bh)
    df.to_csv(OUT / "f1test_pairs.csv", index=False)

    summ = (df.groupby(["unit", "condition", "metric"])
            .agg(est_min=("est_a", lambda s: min(s.min(), df.loc[s.index, "est_b"].min())),
                 est_max=("est_a", lambda s: max(s.max(), df.loc[s.index, "est_b"].max())),
                 min_p_raw=("p_percentile", "min"),
                 sig_raw=("p_percentile", lambda s: int((s < 0.05).sum())),
                 sig_bh10=("p_percentile_bh10", lambda s: int((s < 0.05).sum())),
                 sig_bh20=("p_percentile_bh20", lambda s: int((s < 0.05).sum())),
                 sig_centred_bh10=("p_centred_bh10", lambda s: int((s < 0.05).sum())),
                 min_p_bh10=("p_percentile_bh10", "min")).reset_index())
    summ.to_csv(OUT / "f1test_summary.csv", index=False)
    (OUT / "f1test_summary.md").write_text(
        "# Original study's test (pairwise bootstrap, BH-adjusted), re-implemented\n\n"
        "Pairs significant at 0.05 out of 10. Primary: percentile p, BH over the 10 pairs.\n\n" +
        to_md(summ) + "\n")
    print(f"wrote f1test tables to {OUT}")


if __name__ == "__main__":
    main()
