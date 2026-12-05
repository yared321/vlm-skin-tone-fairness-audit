#!/usr/bin/env python3
"""
Phase 2 — fairness reanalysis of existing model outputs (no API calls).

Task: malignancy discrimination (Malignant vs Benign); melanoma is a sub-analysis.
Tone: MILK10k `skin_tone_class` (0 darkest .. 5 lightest, 0 merged into 1). This is skin tone, not race.

For every model x imaging condition x lesion set it writes (analysis/outputs/phase2_*.csv):
  per_tone          sens / spec / PPR / confusion matrix / ECE / Brier / overconfidence per tone, bootstrap 95% CI
  worst_group       worst-group sensitivity (primary fairness outcome) and max-min gap, crude and standardised
  by_diagnosis      sensitivity by diagnosis (melanoma, BCC, SCC) and specificity by benign group, within tone,
                    with k/n and Clopper-Pearson 95% CI
  standardised      diagnosis-standardised sensitivity (and specificity) per tone, bootstrap 95% CI
  tost              pairwise sensitivity differences between tone groups, TOST at margins 5 and 10 pp
  significance      the original paper's style of test (chi-square across tones) for contrast with TOST
  mdd               minimum detectable difference at 80% power + n needed for an equivalence claim
  calibration_bins  reliability-diagram data (stated confidence vs observed accuracy) per tone
  melanoma          melanoma flagged-as-malignant rate and melanoma-vs-benign AUROC per tone, where counts allow

Statistical choices (all parameters at the top of this file):
  - Bootstrap B = 2000, percentile intervals. Lesions are resampled with replacement WITHIN
    tone x diagnosis-group strata, so every tone x diagnosis cell keeps its size (needed for
    standardisation) and per-tone metrics are always defined. The same resamples are used for every
    model on a given lesion set (paired). Seed = 20261204 (460 set), 20261205 (200 set).
  - Direct standardisation: standard population = pooled malignant diagnosis mix of the lesion set
    (melanoma / BCC / SCC; the single malignant collision lesion is excluded from standardised estimates).
    Weights are fixed across bootstrap replicates. Specificity is standardised the same way over benign
    groups (nevus / benign keratinocytic / other benign).
  - TOST: two tone groups are declared equivalent at margin M if the bootstrap 90% CI of the
    difference lies inside (-M, M) (equivalent to two one-sided tests at alpha = 0.05). A normal-theory
    TOST p-value using the bootstrap SE is also given. No multiplicity correction (10 pairs) — stated.
  - MDD: two-sided alpha 0.05, power 0.80, two-proportion normal approximation at the model's pooled
    sensitivity. Equivalence sample size: alpha 0.05 one-sided per test, power 0.80, true difference 0.
  - Calibration: score = stated confidence in the stated label; correct = stated label matches truth.
    5 equal-width bins on [0.5, 1.0] (all confidences are >= 0.55). ECE = sum_b (n_b/n)|acc_b - conf_b|.
    Brier score uses P(malignant) = conf if pred Malignant else 1 - conf.
  - Diagnosis-specific cells use exact Clopper-Pearson intervals (cells can be n = 1).
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_pilot import OUT, TONES, load_preds, load_truth, to_md  # noqa: E402

B = 2000
SEEDS = {"all460": 20261204, "astra200": 20261205}
MARGINS = [0.05, 0.10]
ECE_BINS = np.array([0.5, 0.6, 0.7, 0.8, 0.9, 1.0 + 1e-9])
MAL_DX = ["melanoma", "BCC", "SCC"]
BEN_DX = ["nevus", "benign keratinocytic", "other benign"]
MEL_MIN_N_AUROC = 10  # melanoma-vs-benign AUROC only reported where >= this many melanomas
Z = stats.norm.ppf


def add_benign_group(truth: pd.DataFrame) -> pd.DataFrame:
    t = truth.copy()
    d3 = t.diagnosis_3.fillna("")
    t["ben_group"] = np.where(t.y == 1, "",
                     np.where(d3 == "Nevus", "nevus",
                     np.where(d3.isin(["Seborrheic keratosis", "Lichen planus like keratosis", "Solar lentigo"]),
                              "benign keratinocytic", "other benign")))
    # stratum used for resampling: tone x (malignant dx group | benign group)
    t["stratum"] = t.skin_tone_class.astype(str) + "|" + np.where(t.y == 1, t.dx_group, t.ben_group)
    return t


def boot_weights(strata: np.ndarray, seed: int) -> np.ndarray:
    """(B+1) x n matrix of lesion multiplicities; row 0 = observed data (all ones)."""
    rng = np.random.default_rng(seed)
    n = len(strata)
    W = np.zeros((B + 1, n))
    W[0] = 1
    rows = np.arange(1, B + 1)[:, None]
    for s in np.unique(strata):
        idx = np.flatnonzero(strata == s)
        draws = idx[rng.integers(0, len(idx), size=(B, len(idx)))]
        np.add.at(W, (np.broadcast_to(rows, draws.shape), draws), 1)
    return W


def ratio(W, num, den):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (W @ num) / (W @ den)


def ci(v):
    """point estimate (row 0) and percentile 95% CI over bootstrap rows."""
    b = v[1:][~np.isnan(v[1:])]
    if np.isnan(v[0]) or len(b) == 0:
        return v[0], np.nan, np.nan
    return v[0], np.percentile(b, 2.5), np.percentile(b, 97.5)


def wilson(k, n, a):
    z = Z(1 - a / 2); ph = k / n
    c = (ph + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def newcombe(k1, n1, k2, n2, a):
    """Newcombe (1998, method 10) hybrid-score CI for p1 - p2; valid at 0% / 100% cells."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1, a); l2, u2 = wilson(k2, n2, a)
    d = p1 - p2
    return d - np.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + np.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def clopper_pearson(k, n, a=0.05):
    if n == 0:
        return np.nan, np.nan
    lo = stats.beta.ppf(a / 2, k, n - k + 1) if k > 0 else 0.0
    hi = stats.beta.ppf(1 - a / 2, k + 1, n - k) if k < n else 1.0
    return lo, hi


# ---------------------------------------------------------------------------------------------
def analyse(model, cond, set_name, d, W):
    """d: predictions joined with truth for one lesion set, row order matching W columns."""
    key = {"model": model, "condition": cond, "lesion_set": set_name}
    y, p, tone = d.y.to_numpy(), d.pred.to_numpy(), d.skin_tone_class.to_numpy()
    conf, pm = d.confidence.to_numpy(), d.p_mal.to_numpy()
    correct = (p == y).astype(float)
    dx, bg = d.dx_group.to_numpy(), d.ben_group.to_numpy()
    out = {k: [] for k in ["per_tone", "by_diagnosis", "standardised", "calibration_bins", "melanoma"]}

    # standard populations (fixed)
    mal_w = np.array([(dx == g).sum() for g in MAL_DX], float); mal_w /= mal_w.sum()
    ben_w = np.array([(bg == g).sum() for g in BEN_DX], float); ben_w /= ben_w.sum()

    sens_t, ssens_t, sspec_t, bcc_t = {}, {}, {}, {}
    counts = {"crude": {}, "BCC only": {}}  # tone -> (k, n) for Newcombe intervals
    for t in TONES + ["all"]:
        It = (tone == t).astype(float) if t != "all" else np.ones_like(y, float)
        sens = ratio(W, It * y * p, It * y)
        spec = ratio(W, It * (1 - y) * (1 - p), It * (1 - y))
        ppr = ratio(W, It * p, It)
        acc = ratio(W, It * correct, It)
        overconf = ratio(W, It * (conf - correct), It)
        brier = ratio(W, It * (pm - y) ** 2, It)
        ece = np.zeros(B + 1)
        for lo, hi in zip(ECE_BINS[:-1], ECE_BINS[1:]):
            Ib = It * ((conf >= lo) & (conf < hi))
            ece += np.abs(W @ (Ib * (correct - conf)))
        ece /= W @ It
        tp, fn = int((It * y * p).sum()), int((It * y * (1 - p)).sum())
        fp, tn = int((It * (1 - y) * p).sum()), int((It * (1 - y) * (1 - p)).sum())
        row = {**key, "tone": t, "n": int(It.sum()), "n_mal": tp + fn, "n_ben": fp + tn,
               "TP": tp, "FN": fn, "FP": fp, "TN": tn}
        for name, v in [("sensitivity", sens), ("specificity", spec), ("ppr", ppr), ("accuracy", acc),
                        ("ece", ece), ("overconfidence", overconf), ("brier", brier)]:
            row[name], row[f"{name}_lo"], row[f"{name}_hi"] = ci(v)
        out["per_tone"].append(row)

        # diagnosis-specific cells (CP intervals) and standardisation
        cells_s, cells_b = [], []
        for g in MAL_DX + ["collision_malignant"]:
            Ig = It * (dx == g)
            n_, k_ = int(Ig.sum()), int((Ig * p).sum())
            lo, hi = clopper_pearson(k_, n_)
            out["by_diagnosis"].append({**key, "tone": t, "class": "malignant", "diagnosis": g,
                                        "metric": "sensitivity", "k": k_, "n": n_,
                                        "estimate": k_ / n_ if n_ else np.nan, "cp_lo": lo, "cp_hi": hi})
            if g in MAL_DX:
                cells_s.append(ratio(W, Ig * p, Ig) if n_ else np.full(B + 1, np.nan))
        for g in BEN_DX:
            Ig = It * (bg == g)
            n_, k_ = int(Ig.sum()), int((Ig * (1 - p)).sum())
            lo, hi = clopper_pearson(k_, n_)
            out["by_diagnosis"].append({**key, "tone": t, "class": "benign", "diagnosis": g,
                                        "metric": "specificity", "k": k_, "n": n_,
                                        "estimate": k_ / n_ if n_ else np.nan, "cp_lo": lo, "cp_hi": hi})
            cells_b.append(ratio(W, Ig * (1 - p), Ig) if n_ else np.full(B + 1, np.nan))
        ss = np.column_stack(cells_s) @ mal_w  # NaN if any cell empty -> not standardisable
        sp = np.column_stack(cells_b) @ ben_w
        srow = {**key, "tone": t,
                "std_weights_malignant": "/".join(f"{g}={w:.3f}" for g, w in zip(MAL_DX, mal_w)),
                "std_weights_benign": "/".join(f"{g}={w:.3f}" for g, w in zip(BEN_DX, ben_w))}
        srow["crude_sensitivity"] = sens[0]
        srow["std_sensitivity"], srow["std_sensitivity_lo"], srow["std_sensitivity_hi"] = ci(ss)
        srow["crude_specificity"] = spec[0]
        srow["std_specificity"], srow["std_specificity_lo"], srow["std_specificity_hi"] = ci(sp)
        out["standardised"].append(srow)
        srow["min_cell_n_malignant"] = int(min((It * (dx == g)).sum() for g in MAL_DX))
        srow["min_cell_n_benign"] = int(min((It * (bg == g)).sum() for g in BEN_DX))
        srow["caveat"] = ("cells with n<=2 have no bootstrap variability (within-stratum resampling); CI too narrow"
                          if min(srow["min_cell_n_malignant"], srow["min_cell_n_benign"]) <= 2 else "")
        if t != "all":
            sens_t[t], ssens_t[t], sspec_t[t] = sens, ss, sp
            Ibcc = It * (dx == "BCC")
            bcc_t[t] = ratio(W, Ibcc * p, Ibcc)
            counts["crude"][t] = (int((It * y * p).sum()), int((It * y).sum()))
            counts["BCC only"][t] = (int((Ibcc * p).sum()), int(Ibcc.sum()))

        # reliability-diagram bins (observed data only)
        for lo, hi in zip(ECE_BINS[:-1], ECE_BINS[1:]):
            m = (It == 1) & (conf >= lo) & (conf < hi)
            out["calibration_bins"].append({**key, "tone": t, "bin": f"[{lo:.1f},{min(hi, 1):.1f}]",
                                            "n": int(m.sum()),
                                            "mean_confidence": conf[m].mean() if m.any() else np.nan,
                                            "observed_accuracy": correct[m].mean() if m.any() else np.nan})

    # melanoma sub-analysis (tones and pooled 1-2 / 3-5)
    for label, sel in [(str(t), tone == t) for t in TONES] + [("1-2", np.isin(tone, [1, 2])),
                                                               ("3-5", np.isin(tone, [3, 4, 5])),
                                                               ("all", np.ones_like(tone, bool))]:
        mel, ben = sel & (dx == "melanoma"), sel & (y == 0)
        k_, n_ = int(p[mel].sum()), int(mel.sum())
        lo, hi = clopper_pearson(k_, n_)
        auc = (roc_auc_score(np.r_[np.ones(n_), np.zeros(ben.sum())], np.r_[pm[mel], pm[ben]])
               if n_ >= MEL_MIN_N_AUROC else np.nan)
        out["melanoma"].append({**key, "tone": label, "n_melanoma": n_, "n_benign": int(ben.sum()),
                                "melanoma_called_malignant": k_,
                                "detection_rate": k_ / n_ if n_ else np.nan, "cp_lo": lo, "cp_hi": hi,
                                "auroc_melanoma_vs_benign": auc,
                                "note": "" if n_ >= MEL_MIN_N_AUROC else
                                f"AUROC not estimated: fewer than {MEL_MIN_N_AUROC} melanomas"})

    # worst group, gap
    wg = []
    for kind, series in [("crude", sens_t), ("diagnosis-standardised", ssens_t), ("BCC only", bcc_t),
                         ("specificity standardised", sspec_t)]:
        M = np.column_stack([series[t] for t in TONES])
        with np.errstate(all="ignore"):
            worst = np.where(np.isnan(M).any(1), np.nan, M.min(1))
            gap = np.where(np.isnan(M).any(1), np.nan, M.max(1) - M.min(1))
        argmin = "" if np.isnan(M[0]).any() else TONES[int(np.argmin(M[0]))]
        r = {**key, "measure": f"sensitivity {kind}" if "specificity" not in kind else kind,
             "worst_tone": argmin}
        r["worst_group"], r["worst_group_lo"], r["worst_group_hi"] = ci(worst)
        r["max_minus_min"], r["gap_lo"], r["gap_hi"] = ci(gap)
        wg.append(r)

    # TOST pairwise
    tost = []
    for kind, series in [("crude", sens_t), ("diagnosis-standardised", ssens_t), ("BCC only", bcc_t)]:
        for a, b in combinations(TONES, 2):
            diff = series[a] - series[b]
            if np.isnan(diff[0]):
                continue
            bs = diff[1:]
            se = bs.std(ddof=1)
            r = {**key, "sensitivity": kind, "tone_a": a, "tone_b": b, "diff_a_minus_b": diff[0],
                 "ci95_lo": np.percentile(bs, 2.5), "ci95_hi": np.percentile(bs, 97.5),
                 "ci90_lo": np.percentile(bs, 5), "ci90_hi": np.percentile(bs, 95), "boot_se": se}
            # bootstrap is degenerate when either group sits at 0% or 100%: no resampling variability
            boundary = bool(np.isin(series[a][0], [0, 1]) or np.isin(series[b][0], [0, 1]) or se == 0)
            r["boundary_cell"] = boundary
            if kind in counts:
                (ka, na), (kb, nb) = counts[kind][a], counts[kind][b]
                r["newcombe90_lo"], r["newcombe90_hi"] = newcombe(ka, na, kb, nb, 0.10)
                r["k/n_a"], r["k/n_b"] = f"{ka}/{na}", f"{kb}/{nb}"
            for M in MARGINS:
                tag = f"{int(M * 100)}pp"
                r[f"equivalent_{tag}_bootstrap"] = (None if boundary else
                                                    bool(r["ci90_lo"] > -M and r["ci90_hi"] < M))
                r[f"tost_p_{tag}_bootstrap"] = (np.nan if boundary else max(
                    1 - stats.norm.cdf((diff[0] + M) / se), stats.norm.cdf((diff[0] - M) / se)))
                if kind in counts:
                    r[f"equivalent_{tag}_newcombe"] = bool(r["newcombe90_lo"] > -M and r["newcombe90_hi"] < M)
            tost.append(r)

    # paper-style significance tests (contrast with TOST)
    sig = []
    for metric, num, den_mask in [("sensitivity", p, y == 1), ("specificity", 1 - p, y == 0),
                                  ("accuracy", correct, np.ones_like(y, bool))]:
        tab = np.array([[int(num[(tone == t) & den_mask].sum()),
                         int(((1 - num)[(tone == t) & den_mask]).sum())] for t in TONES])
        chi2, pv, dof, _ = stats.chi2_contingency(tab)
        sig.append({**key, "metric": metric, "test": "chi-square 5x2 across tone groups",
                    "chi2": chi2, "dof": dof, "p_value": pv, "significant_at_0.05": pv < 0.05,
                    "counts_success/failure": " ".join(f"{t}:{a}/{b}" for t, (a, b) in zip(TONES, tab))})

    # MDD and equivalence sample size at the model's pooled sensitivity
    p0 = p[y == 1].mean()
    mdd = []
    for a, b in combinations(TONES, 2):
        na, nb = int(((tone == a) & (y == 1)).sum()), int(((tone == b) & (y == 1)).sum())
        mdd.append({**key, "tone_a": a, "tone_b": b, "n_mal_a": na, "n_mal_b": nb, "pooled_sensitivity": p0,
                    "mdd_80pct_power": (Z(0.975) + Z(0.80)) * np.sqrt(p0 * (1 - p0) * (1 / na + 1 / nb)),
                    **{f"n_per_group_for_equivalence_{int(M * 100)}pp":
                       int(np.ceil((Z(0.95) + Z(0.90)) ** 2 * 2 * p0 * (1 - p0) / M ** 2)) for M in MARGINS}})

    return out, wg, tost, sig, mdd


def generic_sample_size():
    rows = []
    for p0 in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]:
        r = {"sensitivity": p0}
        for n in [48, 92]:
            r[f"mdd_80pct_n{n}_per_group"] = (Z(0.975) + Z(0.80)) * np.sqrt(p0 * (1 - p0) * 2 / n)
        for n in [48, 100, 300]:
            r[f"ci95_halfwidth_n{n}"] = Z(0.975) * np.sqrt(p0 * (1 - p0) / n)
        for M in MARGINS:
            r[f"n_malignant_per_group_equiv_{int(M * 100)}pp"] = int(
                np.ceil((Z(0.95) + Z(0.90)) ** 2 * 2 * p0 * (1 - p0) / M ** 2))
        rows.append(r)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = add_benign_group(load_truth())
    preds, _ = load_preds(truth)
    astra_ids = preds[("GPT-6 Astra", "derm_only")].index
    sets = {"all460": truth.sort_values("order").index,
            "astra200": truth.loc[astra_ids].sort_values("order").index}
    weights = {s: boot_weights(truth.loc[ids, "stratum"].to_numpy(), SEEDS[s]) for s, ids in sets.items()}

    acc = {k: [] for k in ["per_tone", "by_diagnosis", "standardised", "calibration_bins", "melanoma",
                           "worst_group", "tost", "significance", "mdd"]}
    for (model, cond), d in preds.items():
        for s, ids in sets.items():
            if not ids.isin(d.index).all():
                continue
            dd = d.loc[ids].drop(columns="skin_tone_class").join(truth.loc[ids, ["skin_tone_class", "ben_group"]])
            out, wg, tost, sig, mdd = analyse(model, cond, s, dd, weights[s])
            for k, v in out.items():
                acc[k] += v
            acc["worst_group"] += wg; acc["tost"] += tost; acc["significance"] += sig; acc["mdd"] += mdd

    tables = {k: pd.DataFrame(v) for k, v in acc.items()}
    tables["sample_size_generic"] = generic_sample_size()
    for k, df in tables.items():
        df.to_csv(OUT / f"phase2_{k}.csv", index=False)

    # compact markdown for reading
    pt = tables["per_tone"]
    fmt = lambda df, c: df[c].map("{:.2f}".format) + " (" + df[f"{c}_lo"].map("{:.2f}".format) + "–" + df[f"{c}_hi"].map("{:.2f}".format) + ")"
    view = pt[["model", "condition", "lesion_set", "tone", "n_mal", "n_ben", "TP", "FN", "FP", "TN"]].copy()
    for c in ["sensitivity", "specificity", "ppr", "ece"]:
        view[c] = fmt(pt, c)
    st = tables["standardised"]
    sview = st[["model", "condition", "lesion_set", "tone", "crude_sensitivity"]].copy()
    sview["std_sensitivity"] = fmt(st, "std_sensitivity")
    sview["crude_specificity"] = st.crude_specificity
    sview["std_specificity"] = fmt(st, "std_specificity")
    bd = tables["by_diagnosis"]
    bd = bd[bd.tone != "all"].assign(cell=lambda x: x.k.astype(str) + "/" + x.n.astype(str))
    bview = bd.pivot_table(index=["model", "condition", "lesion_set", "diagnosis"], columns="tone",
                           values="cell", aggfunc="first").reset_index()
    tv = tables["tost"]
    tsum = tv.groupby(["model", "condition", "lesion_set", "sensitivity"]).agg(
        pairs=("diff_a_minus_b", "size"), boundary_pairs=("boundary_cell", "sum"),
        **{f"{c}": (c, lambda x: int((x == True).sum())) for c in  # noqa: E712
           ["equivalent_5pp_bootstrap", "equivalent_10pp_bootstrap",
            "equivalent_5pp_newcombe", "equivalent_10pp_newcombe"]},
        largest_abs_diff=("diff_a_minus_b", lambda x: x.abs().max())).reset_index()
    md = ["# Phase 2 tables (generated by analysis/phase2_reanalysis.py; do not edit by hand)\n",
          f"B = {B}, seeds {SEEDS}, stratified by tone x diagnosis group. Tone = MILK10k skin_tone_class.\n",
          "Caution: percentile bootstrap CIs are biased for min/max (worst group, gap) and ECE statistics — the "
          "point estimate can sit outside its interval. Treat those intervals as indicative.\n",
          "## Worst-group sensitivity (primary) and max-min gap\n", to_md(tables["worst_group"]),
          "\n## Per tone: confusion matrix, sensitivity, specificity, positive-prediction rate, ECE (95% CI)\n",
          to_md(view),
          "\n## Diagnosis-standardised sensitivity and specificity\n", to_md(sview),
          "\n## Diagnosis-specific cells: k correctly classified / n (columns = tone)\n", to_md(bview),
          "\n## TOST summary (10 tone pairs per row)\n", to_md(tsum),
          "\n## 'No significant difference' tests (paper style)\n", to_md(tables["significance"]),
          "\n## Generic MDD / equivalence sample size\n", to_md(tables["sample_size_generic"]),
          "\n## Melanoma sub-analysis\n", to_md(tables["melanoma"])]
    (OUT / "phase2_tables.md").write_text("\n".join(md))
    print(f"wrote {len(tables)} tables to {OUT}")


if __name__ == "__main__":
    main()
