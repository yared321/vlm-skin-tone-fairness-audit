#!/usr/bin/env python3
"""
Analysis of the December 2026 re-runs (analysis/runs/*/calls.jsonl). No API calls.

Task: malignancy discrimination (Malignant vs Benign); melanoma is a sub-analysis.
Tone: MILK10k `skin_tone_class` (image-estimated skin tone, 0 merged into 1). Not race.

Analysis units (all on the 460-lesion set, original prompt):
  gpt-5.2 | effort none (API default)  repeats 1-3 and majority-of-3     [run armA_52_luna]
  gpt-5.6-luna | effort medium (default) repeats 1-3 and majority-of-3   [run armA_52_luna]
  gpt-5.2 | effort medium (set explicitly), single run                    [run armM]
  gpt-6-astra | effort medium (default), single run = first 200 lesions from the Group 2 pilot CSV
                + remaining 260 from run astra_rest (two run dates; flagged)
each for derm_only and derm_plus_clin.

Every unit goes through phase2_reanalysis.analyse() with the SAME stratified bootstrap weights as
Phase 2 (B = 2000, seed 20261204), so all CIs are paired across units.

Majority-of-3 units: pred = label given by >= 2 of 3 repeats; p_mal = mean of the three P(malignant);
confidence = max(p_mal, 1 - p_mal). Calibration (ECE/Brier/overconfidence) for majority units is not a
property of any single model call and is not interpreted.

Extra outputs:
  newruns_pairs.csv       three-way tone-pair classification (Newcombe: equivalent / exceeds margin /
                          inconclusive) at 10 pp (primary) and 5 pp, crude and BCC-only sensitivity
  newruns_stability.csv   unanimity, Fleiss' kappa, per-tone flip rate, range of per-tone sensitivity
                          across repeats, pair-class changes across repeats
  newruns_agreement.csv   label agreement between the earlier Group 2 run and each re-run repeat
  newruns_effort.csv      paired bootstrap: effort medium minus effort none (each repeat, and majority)
"""
from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_pilot import OUT, TONES, load_preds, load_truth, to_md  # noqa: E402
from phase2_reanalysis import (B, SEEDS, add_benign_group, analyse, boot_weights,  # noqa: E402
                               ci, newcombe, ratio)

RUNS = Path(__file__).resolve().parent / "runs"
CONDS = ["derm_only", "derm_plus_clin"]
LABEL = {"gpt-5.2": "GPT-5.2", "gpt-5.6-luna": "GPT-5.6 Luna", "gpt-6-astra": "GPT-6 Astra"}


# ---------------------------------------------------------------------------------------------
def load_runs() -> pd.DataFrame:
    """One row per successful call; only the fields needed (fast, no nested normalisation)."""
    rows = []
    for tag in ["armA_52_luna", "armM", "astra_rest", "armB", "armB_medium"]:
        if tag.startswith("armB") and not (RUNS / tag / "calls.jsonl").exists():
            continue  # revised-prompt arm (optional until run)
        for line in (RUNS / tag / "calls.jsonl").read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            resp = (r["attempts"][-1].get("response") or {})
            rows.append({"run": tag, "model": r["model_requested"], "model_returned": r.get("model_returned"),
                         "effort": (resp.get("reasoning") or {}).get("effort"),
                         "effort_sent": r["settings_sent"].get("reasoning_effort", "(default)"),
                         "condition": r["condition"], "prompt_id": r["prompt_id"], "repeat": r["repeat"],
                         "lesion_id": r["lesion_id"], "status": r["status"],
                         "y_pred": r.get("pred"), "confidence": r.get("confidence"),
                         "dx_named": r.get("diagnosis"),
                         "n_attempts": len(r["attempts"]), "started_utc": r["started_utc"]})
    df = pd.DataFrame(rows)
    df["pred"] = (df.y_pred == "Malignant").astype(int)
    rev = df.prompt_id == "revised"
    # original prompt: confidence in the stated label -> P(malignant). Revised: the model's p_malignant directly;
    # 'confidence' becomes the probability it gives to its own label (can be < 0.5 if pred and p disagree).
    df["p_mal"] = np.where(rev, df.confidence, np.where(df.pred == 1, df.confidence, 1 - df.confidence))
    df["confidence"] = np.where(rev, np.where(df.pred == 1, df.p_mal, 1 - df.p_mal), df.confidence)
    df["pred_p_disagree"] = rev & ((df.p_mal >= 0.5).astype(int) != df.pred)
    return df


def build_units(runs: pd.DataFrame, truth: pd.DataFrame, old: dict) -> dict:
    """(unit label, condition) -> DataFrame indexed by lesion_id with pred, p_mal, confidence."""
    units = {}
    ok = runs[runs.status == "ok"]
    for (model, effort, cond, prompt), g in ok.groupby(["model", "effort", "condition", "prompt_id"]):
        if model == "gpt-6-astra":
            continue
        name = f"{LABEL[model]} · effort {effort}" + (" · revised prompt" if prompt == "revised" else "")
        reps = sorted(g.repeat.unique())
        for rep in reps:
            d = g[g.repeat == rep].set_index("lesion_id")[["pred", "p_mal", "confidence"]]
            units[(name + (f" · rep {rep}" if len(reps) > 1 else ""), cond)] = d
        if len(reps) == 3:
            w = g.pivot(index="lesion_id", columns="repeat", values=["pred", "p_mal"])
            maj = pd.DataFrame({"pred": (w["pred"].sum(axis=1) >= 2).astype(int), "p_mal": w["p_mal"].mean(axis=1)})
            maj["confidence"] = np.maximum(maj.p_mal, 1 - maj.p_mal)
            units[(name + " · majority of 3", cond)] = maj
    for cond in CONDS:  # Astra: 200 from the Group 2 pilot CSV + 260 from astra_rest
        a_old = old[("GPT-6 Astra", cond)][["pred", "p_mal", "confidence"]]
        a_new = ok[(ok.model == "gpt-6-astra") & (ok.condition == cond)].set_index("lesion_id")[
            ["pred", "p_mal", "confidence"]]
        assert not set(a_old.index) & set(a_new.index)
        units[("GPT-6 Astra · effort medium · 200 pilot + 260 new", cond)] = pd.concat([a_old, a_new])
    for k, d in units.items():
        assert len(d) == 460 and d.index.isin(truth.index).all(), k
    return units


def classify(tost: pd.DataFrame, margin: float) -> pd.DataFrame:
    t = tost[tost.sensitivity.isin(["crude", "BCC only"])]
    out = []
    for _, r in t.iterrows():
        ka, na = map(int, r["k/n_a"].split("/")); kb, nb = map(int, r["k/n_b"].split("/"))
        lo90, hi90 = newcombe(ka, na, kb, nb, 0.10)
        lo95, hi95 = newcombe(ka, na, kb, nb, 0.05)
        cls = ("equivalent" if (lo90 > -margin and hi90 < margin) else
               "exceeds margin" if (lo95 > margin or hi95 < -margin) else "inconclusive")
        out.append({"model": r.model, "condition": r.condition, "sensitivity": r.sensitivity,
                    "tone_a": r.tone_a, "tone_b": r.tone_b, "k/n_a": r["k/n_a"], "k/n_b": r["k/n_b"],
                    "diff": r.diff_a_minus_b, "newcombe95_lo": lo95, "newcombe95_hi": hi95,
                    "newcombe90_lo": lo90, "newcombe90_hi": hi90, "margin": margin, "class": cls})
    return pd.DataFrame(out)


def fleiss_kappa(labels: np.ndarray) -> float:
    """labels: n_items x n_raters, binary."""
    n, m = labels.shape
    ones = labels.sum(1)
    counts = np.column_stack([m - ones, ones])
    p_j = counts.sum(0) / (n * m)
    P_i = ((counts ** 2).sum(1) - m) / (m * (m - 1))
    Pe = (p_j ** 2).sum()
    return (P_i.mean() - Pe) / (1 - Pe)


def stability(runs, truth, pairs):
    rows = []
    ok = runs[(runs.status == "ok") & (runs.run == "armA_52_luna")]
    for (model, cond), g in ok.groupby(["model", "condition"]):
        w = g.pivot(index="lesion_id", columns="repeat", values="pred")
        t = truth.loc[w.index]
        unan = (w.nunique(1) == 1)
        name = LABEL[model]
        r = {"model": name, "condition": cond, "n_lesions": len(w),
             "unanimous_all": unan.mean(), "fleiss_kappa": fleiss_kappa(w.to_numpy()),
             "unanimous_malignant": unan[t.y == 1].mean(), "unanimous_benign": unan[t.y == 0].mean()}
        for tone in TONES:
            r[f"flip_rate_tone{tone}"] = 1 - unan[t.skin_tone_class == tone].mean()
            mal = (t.skin_tone_class == tone) & (t.y == 1)
            s = w[mal].mean(axis=0)
            r[f"sens_range_tone{tone}"] = s.max() - s.min()
            bcc = (t.skin_tone_class == tone) & (t.dx_group == "BCC")
            sb = w[bcc].mean(axis=0)
            r[f"bcc_sens_range_tone{tone}"] = sb.max() - sb.min()
        for M in (0.10, 0.05):
            p = pairs[(pairs.margin == M) & (pairs.condition == cond) & (pairs.sensitivity == "crude") &
                      pairs.model.str.startswith(name) & pairs.model.str.contains(" · rep ")]
            per_pair = p.groupby(["tone_a", "tone_b"])["class"].nunique()
            r[f"pairs_class_changes_across_repeats_{int(M * 100)}pp"] = int((per_pair > 1).sum())
        rows.append(r)
    return pd.DataFrame(rows)


def agreement(units, old):
    """Label agreement: earlier Group 2 run vs each re-run repeat, and repeat vs repeat."""
    rows = []
    for (oname, nname) in [("GPT-5.2", "GPT-5.2 · effort none"), ("GPT-5.6 Luna", "GPT-5.6 Luna · effort medium")]:
        for cond in CONDS:
            o = old[(oname, cond)].pred
            reps = {k: units[(f"{nname} · rep {k}", cond)].pred for k in (1, 2, 3)}
            r = {"model": oname, "condition": cond, "n": len(o)}
            for k, v in reps.items():
                r[f"earlier_vs_rep{k}"] = (o == v.loc[o.index]).mean()
            for a, b in combinations(reps, 2):
                r[f"rep{a}_vs_rep{b}"] = (reps[a] == reps[b].loc[reps[a].index]).mean()
            r["earlier_mean"] = np.mean([r[f"earlier_vs_rep{k}"] for k in (1, 2, 3)])
            r["within_rerun_mean"] = np.mean([r[f"rep{a}_vs_rep{b}"] for a, b in combinations(reps, 2)])
            rows.append(r)
    return pd.DataFrame(rows)


def fair_stats(truth, ids, W):
    """Returns f(pred) -> dict of bootstrap vectors for the headline fairness measures."""
    y = truth.loc[ids, "y"].to_numpy(); tone = truth.loc[ids, "skin_tone_class"].to_numpy()
    bcc = (truth.loc[ids, "dx_group"] == "BCC").to_numpy()

    def stats_(p):
        overall = ratio(W, y * p, y.astype(float))
        spec = ratio(W, (1 - y) * (1 - p), (1 - y).astype(float))
        st = np.column_stack([ratio(W, (tone == t) * y * p, (tone == t) * y) for t in TONES])
        sb = np.column_stack([ratio(W, (tone == t) * bcc * p, ((tone == t) * bcc).astype(float)) for t in TONES])
        return {"sensitivity overall": overall, "specificity overall": spec,
                "worst-group sensitivity": st.min(1), "sensitivity gap (max-min)": st.max(1) - st.min(1),
                "BCC-only worst group": sb.min(1), "BCC-only gap (max-min)": sb.max(1) - sb.min(1)}
    return stats_


def effort_contrast(units, truth, ids, W):
    """Paired bootstrap: GPT-5.2 effort medium minus effort none (each repeat + majority)."""
    stats_ = fair_stats(truth, ids, W)
    rows = []
    for cond in CONDS:
        med = stats_(units[("GPT-5.2 · effort medium", cond)].loc[ids, "pred"].to_numpy())
        for ref in ["rep 1", "rep 2", "rep 3", "majority of 3"]:
            base = stats_(units[(f"GPT-5.2 · effort none · {ref}", cond)].loc[ids, "pred"].to_numpy())
            for k in med:
                d, lo, hi = ci(med[k] - base[k])
                rows.append({"condition": cond, "comparator (effort none)": ref, "measure": k,
                             "effort_medium": med[k][0], "effort_none": base[k][0],
                             "difference": d, "ci95_lo": lo, "ci95_hi": hi})
    return pd.DataFrame(rows)


REVISED_PAIRS = [  # revised-prompt unit -> original-prompt comparators (same model and effort)
    ("GPT-5.2 · effort none · revised prompt", ["GPT-5.2 · effort none · rep 1", "GPT-5.2 · effort none · rep 2",
                                                "GPT-5.2 · effort none · rep 3"]),
    ("GPT-5.6 Luna · effort medium · revised prompt", ["GPT-5.6 Luna · effort medium · rep 1",
                                                       "GPT-5.6 Luna · effort medium · rep 2",
                                                       "GPT-5.6 Luna · effort medium · rep 3"]),
    ("GPT-5.2 · effort medium · revised prompt", ["GPT-5.2 · effort medium"]),
]


def prompt_contrast(units, truth, ids, W):
    """Paired bootstrap: revised prompt minus original prompt, same model and effort."""
    stats_ = fair_stats(truth, ids, W)
    rows = []
    for rev, refs in REVISED_PAIRS:
        for cond in CONDS:
            if (rev, cond) not in units:
                continue
            r = stats_(units[(rev, cond)].loc[ids, "pred"].to_numpy())
            for ref in refs:
                b = stats_(units[(ref, cond)].loc[ids, "pred"].to_numpy())
                for k in r:
                    d, lo, hi = ci(r[k] - b[k])
                    rows.append({"revised_unit": rev, "condition": cond, "original_comparator": ref, "measure": k,
                                 "revised": r[k][0], "original": b[k][0], "difference": d,
                                 "ci95_lo": lo, "ci95_hi": hi})
    return pd.DataFrame(rows)


def named_dx(text):
    t = str(text or "").lower()
    for key, pat in [("melanoma", "melanoma"), ("BCC", "basal cell"),
                     ("SCC", "squamous|bowen|keratoacanthoma"), ("actinic keratosis", "actinic")]:
        if pd.Series([t]).str.contains(pat).iloc[0]:
            return key
    return "other benign"


def revised_diagnoses(runs, truth):
    """Revised prompt: what the model named, by true diagnosis group and tone; and pred/p disagreement."""
    rv = runs[(runs.prompt_id == "revised") & (runs.status == "ok") & runs.run.isin(["armB", "armB_medium"])].copy()
    if rv.empty:
        return pd.DataFrame(), pd.DataFrame()
    rv["unit"] = rv.model.map(LABEL) + " · effort " + rv.effort
    rv = rv.join(truth[["y", "dx_group", "skin_tone_class"]], on="lesion_id", rsuffix="_t")
    rv["named"] = rv.dx_named.map(named_dx)
    mal = rv[rv.y == 1]
    tab = (mal.groupby(["unit", "condition", "dx_group", "named"]).agg(
        n=("lesion_id", "size"), called_malignant=("pred", "sum"),
        **{f"tone{t}": ("skin_tone_class", lambda x, t=t: int((x == t).sum())) for t in TONES}).reset_index())
    dis = rv.groupby(["unit", "condition"]).agg(n=("lesion_id", "size"),
                                                pred_vs_p_disagree=("pred_p_disagree", "sum")).reset_index()
    return tab, dis


def auroc_table(units, truth, ids, W):
    """Overall AUROC of P(malignant) per unit (bootstrap 95% CI, weighted by resample multiplicity), and
    paired differences for the model contrasts used in the paper. Majority units use the mean of 3 runs."""
    from sklearn.metrics import roc_auc_score
    y = truth.loc[ids, "y"].to_numpy()

    def boot(score):
        return np.array([roc_auc_score(y, score, sample_weight=w) for w in W])

    cache, rows = {}, []
    for (name, cond), d in units.items():
        cache[(name, cond)] = boot(d.loc[ids, "p_mal"].to_numpy())
        a, lo, hi = ci(cache[(name, cond)])
        rows.append({"unit": name, "condition": cond, "contrast": "", "auroc": a, "ci95_lo": lo, "ci95_hi": hi})
    astra = "GPT-6 Astra · effort medium · 200 pilot + 260 new"
    for cond in CONDS:
        for a_, b_ in [(astra, "GPT-5.2 · effort none · rep 1"), (astra, "GPT-5.2 · effort medium"),
                       ("GPT-5.2 · effort medium", "GPT-5.2 · effort none · rep 1"),
                       (astra, "GPT-5.6 Luna · effort medium · rep 1")]:
            d, lo, hi = ci(cache[(a_, cond)] - cache[(b_, cond)])
            rows.append({"unit": a_, "condition": cond, "contrast": f"minus {b_}", "auroc": d,
                         "ci95_lo": lo, "ci95_hi": hi})
        for rev, refs in REVISED_PAIRS:
            if (rev, cond) in cache:
                d, lo, hi = ci(cache[(rev, cond)] - cache[(refs[0], cond)])
                rows.append({"unit": rev, "condition": cond, "contrast": f"minus {refs[0]}", "auroc": d,
                             "ci95_lo": lo, "ci95_hi": hi})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = add_benign_group(load_truth())
    old, _ = load_preds(truth)
    runs = load_runs()
    runs.to_csv(OUT / "newruns_predictions.csv", index=False)
    units = build_units(runs, truth, old)

    ids = truth.sort_values("order").index
    W = boot_weights(truth.loc[ids, "stratum"].to_numpy(), SEEDS["all460"])

    acc = {k: [] for k in ["per_tone", "by_diagnosis", "standardised", "calibration_bins", "melanoma",
                           "worst_group", "tost", "significance", "mdd"]}
    for (name, cond), d in units.items():
        dd = d.loc[ids].join(truth.loc[ids, ["y", "dx_group", "ben_group", "skin_tone_class"]])
        out, wg, tost, sig, mdd = analyse(name, cond, "all460", dd, W)
        for k, v in out.items():
            acc[k] += v
        acc["worst_group"] += wg; acc["tost"] += tost; acc["significance"] += sig; acc["mdd"] += mdd
    tables = {k: pd.DataFrame(v) for k, v in acc.items()}
    tables["pairs"] = pd.concat([classify(tables["tost"], 0.10), classify(tables["tost"], 0.05)])
    tables["stability"] = stability(runs, truth, tables["pairs"])
    tables["agreement"] = agreement(units, old)
    tables["effort"] = effort_contrast(units, truth, ids, W)
    prov = (runs.groupby(["run", "model", "model_returned", "effort_sent", "effort", "condition", "prompt_id"])
            .agg(calls=("lesion_id", "size"), ok=("status", lambda s: int((s == "ok").sum())),
                 retried=("n_attempts", lambda s: int((s > 1).sum())),
                 first_utc=("started_utc", "min"), last_utc=("started_utc", "max")).reset_index())
    tables["provenance"] = prov
    tables["auroc"] = auroc_table(units, truth, ids, W)
    tables["prompt"] = prompt_contrast(units, truth, ids, W)
    tables["revised_named_dx"], tables["revised_disagreement"] = revised_diagnoses(runs, truth)
    for k, df in tables.items():
        df.to_csv(OUT / f"newruns_{k}.csv", index=False)

    # ---- markdown digest
    f2 = lambda v, lo, hi: f"{v:.2f} ({lo:.2f}–{hi:.2f})"
    pt = tables["per_tone"]
    sens = pt.assign(cell=[f2(*x) for x in zip(pt.sensitivity, pt.sensitivity_lo, pt.sensitivity_hi)]) \
        .pivot_table(index=["model", "condition"], columns="tone", values="cell", aggfunc="first").reset_index()
    spec = pt.assign(cell=[f2(*x) for x in zip(pt.specificity, pt.specificity_lo, pt.specificity_hi)]) \
        .pivot_table(index=["model", "condition"], columns="tone", values="cell", aggfunc="first").reset_index()
    wg = tables["worst_group"]
    wgv = wg[wg.measure.isin(["sensitivity crude", "sensitivity BCC only", "sensitivity diagnosis-standardised"])]
    wgv = wgv.assign(worst=[f2(*x) for x in zip(wgv.worst_group, wgv.worst_group_lo, wgv.worst_group_hi)],
                     gap=[f2(*x) for x in zip(wgv.max_minus_min, wgv.gap_lo, wgv.gap_hi)])[
        ["model", "condition", "measure", "worst_tone", "worst", "gap"]]
    pr = tables["pairs"]
    psum = (pr.groupby(["model", "condition", "sensitivity", "margin"])["class"].value_counts()
            .unstack(fill_value=0).reset_index())
    sig = tables["significance"][["model", "condition", "metric", "p_value"]] \
        .pivot_table(index=["model", "condition"], columns="metric", values="p_value").reset_index()
    md = ["# New runs (Dec 2026) — tables (generated by analysis/new_runs_analysis.py; do not edit by hand)\n",
          f"460 lesions, original prompt. B = {B}, seed {SEEDS['all460']}, stratified tone x diagnosis; same "
          "resamples as Phase 2 (paired). Tone = MILK10k skin_tone_class (not race). Percentile CIs for "
          "worst-group and gap are biased (min/max statistics) — indicative only. Astra = 200 lesions from the "
          "Group 2 pilot run + 260 from run astra_rest (different dates).\n",
          "## Provenance\n", to_md(prov),
          "\n## Sensitivity by tone, 95% CI\n", to_md(sens),
          "\n## Specificity by tone, 95% CI\n", to_md(spec),
          "\n## Worst-group sensitivity and max–min gap, 95% CI\n", to_md(wgv),
          "\n## Tone-pair classification (Newcombe; 10 pairs per row)\n", to_md(psum),
          "\n## Paper-style chi-square p-values across tones\n", to_md(sig),
          "\n## Effort medium minus effort none (GPT-5.2), paired bootstrap 95% CI\n", to_md(tables["effort"]),
          "\n## Repeat stability (3 repeats, effort = API default)\n", to_md(tables["stability"]),
          "\n## Label agreement: earlier Group 2 run vs re-runs\n", to_md(tables["agreement"])]
    (OUT / "newruns_tables.md").write_text("\n".join(md))
    print(f"wrote {len(tables)} newruns tables to {OUT}")


if __name__ == "__main__":
    main()
