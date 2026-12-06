#!/usr/bin/env python3
"""
Build the manuscript tables (paper/tables/*.md) from analysis/outputs/*.csv.
Run after verify_pilot.py and phase2_reanalysis.py (analysis/run_all.py does this).

Adds one analysis on top of Phase 2: a three-way classification of every tone-group pair at margin M,
using Newcombe hybrid-score intervals for the difference in sensitivity:
  equivalent         90% CI within (-M, +M)
  exceeds margin     95% CI entirely outside [-M, +M]   (unadjusted; the study is exploratory)
  inconclusive       otherwise
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase2_reanalysis import newcombe  # noqa: E402
from verify_pilot import OUT, ROOT, load_truth, to_md  # noqa: E402

TABLES = ROOT / "paper" / "tables"
COND = {"derm_only": "Dermoscopy", "derm_plus_clin": "Dermoscopy + close-up"}
ASTRA = "GPT-6 Astra · effort medium · 200 pilot + 260 new"
# Primary analysis = logged December 2026 re-runs (new_runs_analysis.py). Display name -> analysis unit.
# For models run 3 times, repeat 1 (the first run, not chosen on results) is the main estimate; ranges in Table 4.
SOURCES = {
    "newruns": {"prefix": "newruns", "units": {
        "GPT-5.2, effort none (default)": "GPT-5.2 · effort none · rep 1",
        "GPT-5.2, effort medium": "GPT-5.2 · effort medium",
        "GPT-5.6 Luna": "GPT-5.6 Luna · effort medium · rep 1",
        "GPT-6 Astra": ASTRA}, "sets": None},
    # Supplementary: the earlier Group 2 pilot run (unlogged settings; Astra on the first 200 lesions only)
    "pilot": {"prefix": "phase2", "units": {"GPT-5.2": "GPT-5.2", "GPT-5.6 Luna": "GPT-5.6 Luna",
                                            "GPT-6 Astra": "GPT-6 Astra"},
              "sets": {"GPT-5.2": "all460", "GPT-5.6 Luna": "all460", "GPT-6 Astra": "astra200"}},
}


def ci_str(est, lo, hi, nd=2):
    sep = " to " if min(lo, hi) < 0 else "–"
    return f"{est:.{nd}f} ({lo:.{nd}f}{sep}{hi:.{nd}f})"


def load(src, name):
    """Rows of one output table for the source's units, with `model` replaced by the display name."""
    cfg = SOURCES[src]
    df = pd.read_csv(OUT / f"{cfg['prefix']}_{name}.csv")
    inv = {v: k for k, v in cfg["units"].items()}
    df = df[df.model.isin(inv)].copy()
    if cfg["sets"]:
        df = df[df.apply(lambda r: r.lesion_set == cfg["sets"][r.model], axis=1)]
    df["model"] = df.model.map(inv)
    return df


def order(src):
    return list(SOURCES[src]["units"])


def table1(truth):
    t = truth.copy()
    rows = []
    for tone in [1, 2, 3, 4, 5, "Total"]:
        s = t if tone == "Total" else t[t.skin_tone_class == tone]
        rows.append({
            "Tone group": tone, "Lesions": len(s), "Malignant": int(s.y.sum()), "Benign": int((s.y == 0).sum()),
            "Melanoma": int((s.dx_group == "melanoma").sum()), "BCC": int((s.dx_group == "BCC").sum()),
            "SCC*": int((s.dx_group == "SCC").sum()),
            "Malignant collision": int((s.dx_group == "collision_malignant").sum()),
            "No histopathology†": int((s.diagnosis_confirm_type != "histopathology").sum()),
        })
    note = ("\n\n*SCC includes invasive SCC, SCC in situ and keratoacanthoma. †Single-contributor clinical "
            "assessment. Tone group = MILK10k `skin_tone_class` (1 darkest, raw class 0 [n = 6] merged into 1; "
            "5 lightest), estimated from images.")
    return "## Table 1. Composition of the MILK10k 460-lesion subset by skin-tone group\n\n" + \
        to_md(pd.DataFrame(rows)) + note


def table2(src="newruns"):
    pt = load(src, "per_tone")
    rows = []
    for m in order(src):
        for c in COND:
            s = pt[(pt.model == m) & (pt.condition == c)]
            if s.empty:
                continue
            for _, r in s.iterrows():
                rows.append({"Model": m, "Images": COND[c], "Tone": r.tone, "n mal/ben": f"{r.n_mal}/{r.n_ben}",
                             "TP/FN/FP/TN": f"{r.TP}/{r.FN}/{r.FP}/{r.TN}",
                             "Sensitivity": ci_str(r.sensitivity, r.sensitivity_lo, r.sensitivity_hi),
                             "Specificity": ci_str(r.specificity, r.specificity_lo, r.specificity_hi),
                             "Called malignant": f"{r.ppr:.2f}"})
    if src == "newruns":
        note = ("\n\nAll models: 460 lesions, December 2026 re-runs. GPT-5.2 (effort none) and Luna: repeat 1 of 3. "
                "Astra: 200 lesions from the earlier pilot run + 260 from the re-run. 95% percentile bootstrap CIs "
                "(B = 2000, stratified by tone × diagnosis, same resamples for every model).")
        title = "## Table 2. Sensitivity, specificity and positive-call rate by skin-tone group"
    else:
        note = ("\n\nEarlier Group 2 pilot run (settings not logged). GPT-5.2 and Luna: 460 lesions; Astra: first "
                "200 lesions of the subset file (not tone-balanced). 95% percentile bootstrap CIs.")
        title = "## Table S2. Pilot run: sensitivity, specificity and positive-call rate by skin-tone group"
    return title + "\n\n" + to_md(pd.DataFrame(rows)) + note


def classify_pairs(margin, src="pilot"):
    """Three-way classification of all tone pairs for crude and BCC-only sensitivity."""
    t = load(src, "tost")
    t = t[t.sensitivity.isin(["crude", "BCC only"])]
    out = []
    for _, r in t.iterrows():
        ka, na = map(int, r["k/n_a"].split("/")); kb, nb = map(int, r["k/n_b"].split("/"))
        lo90, hi90 = newcombe(ka, na, kb, nb, 0.10)
        lo95, hi95 = newcombe(ka, na, kb, nb, 0.05)
        cls = ("equivalent" if (lo90 > -margin and hi90 < margin) else
               "exceeds margin" if (lo95 > margin or hi95 < -margin) else "inconclusive")
        out.append({**r[["model", "condition", "lesion_set", "sensitivity", "tone_a", "tone_b"]].to_dict(),
                    "diff": r.diff_a_minus_b, "newcombe95_lo": lo95, "newcombe95_hi": hi95,
                    "newcombe90_lo": lo90, "newcombe90_hi": hi90, "margin": margin, "class": cls})
    return pd.DataFrame(out)


def table3(src="newruns"):
    sig, wg, mdd = load(src, "significance"), load(src, "worst_group"), load(src, "mdd")
    cls = pd.concat([classify_pairs(0.10, src), classify_pairs(0.05, src)])
    cls.to_csv(OUT / f"paper_pair_classification_{src}.csv", index=False)
    rows = []
    for m in order(src):
        for c in COND:
            k = (sig.model == m) & (sig.condition == c)
            if not k.any():
                continue
            p_acc = sig[k & (sig.metric == "accuracy")].p_value.iloc[0]
            p_sen = sig[k & (sig.metric == "sensitivity")].p_value.iloc[0]
            w = wg[(wg.model == m) & (wg.condition == c)].set_index("measure")
            d = mdd[(mdd.model == m) & (mdd.condition == c)]
            row = {"Model": m, "Images": COND[c],
                   "χ² p, accuracy": f"{p_acc:.3f}", "χ² p, sensitivity": f"{p_sen:.3f}",
                   "Worst-group sens. (tone)": f"{w.loc['sensitivity crude', 'worst_group']:.2f} "
                                               f"({int(w.loc['sensitivity crude', 'worst_tone'])})",
                   "Sens. gap": f"{w.loc['sensitivity crude', 'max_minus_min']:.2f}",
                   "BCC-only gap": f"{w.loc['sensitivity BCC only', 'max_minus_min']:.2f}",
                   "MDD (80% power)": f"{d.mdd_80pct_power.min():.2f}–{d.mdd_80pct_power.max():.2f}"}
            for M in (0.10, 0.05):
                s = cls[(cls.model == m) & (cls.condition == c) & (cls.sensitivity == "crude") & (cls.margin == M)]
                vc = s["class"].value_counts()
                row[f"Pairs at ±{int(M * 100)} pp: equiv / exceeds / inconcl."] = \
                    f"{vc.get('equivalent', 0)} / {vc.get('exceeds margin', 0)} / {vc.get('inconclusive', 0)}"
            rows.append(row)
    note = ("\n\nχ² tests compare the five tone groups (the 'no significant difference' approach). Pairs: all 10 "
            "tone-group pairs, crude sensitivity, classified with Newcombe intervals (equivalent: 90% CI within "
            "±M; exceeds: 95% CI entirely beyond ±M; unadjusted). MDD: minimum detectable difference in "
            "sensitivity between two tone groups at 80% power, two-sided α = 0.05.")
    if src == "newruns":
        note += " December 2026 re-runs, 460 lesions; GPT-5.2 (effort none) and Luna: repeat 1 (see Table 4)."
        title = "## Table 3. A conventional significance test (χ²) versus worst-group, equivalence and power analysis"
    else:
        note += " Earlier pilot run; Astra: 200-lesion subset."
        title = "## Table S3. Pilot run: conventional significance test (χ²) versus worst-group, equivalence and power"
    return title + "\n\n" + to_md(pd.DataFrame(rows)) + note


def table_s1(src="newruns"):
    bd = load(src, "by_diagnosis")
    bd = bd[(bd.tone != "all") & (bd.diagnosis != "collision_malignant")]
    bd = bd.assign(cell=bd.k.astype(str) + "/" + bd.n.astype(str))
    bd["model"] = pd.Categorical(bd.model, order(src), ordered=True)
    v = bd.pivot_table(index=["model", "condition", "class", "diagnosis"], columns="tone",
                       values="cell", aggfunc="first", observed=True).reset_index()
    v.columns = [f"Tone {c}" if str(c).isdigit() else c for c in v.columns]
    note = ("\n\nMalignant rows: lesions called malignant / lesions (sensitivity). Benign rows: lesions called "
            "benign / lesions (specificity). Benign keratinocytic = seborrhoeic keratosis, lichen planus-like "
            "keratosis, solar lentigo. December 2026 re-runs (GPT-5.2 effort none and Luna: repeat 1).")
    return "## Table S1. Correct calls by diagnosis within skin-tone group\n\n" + to_md(v) + note


def table4():
    """Repeatability over 3 runs (effort = API default) and the effect of GPT-5.2's reasoning-effort setting."""
    wg = pd.read_csv(OUT / "newruns_worst_group.csv")
    sig = pd.read_csv(OUT / "newruns_significance.csv")
    pairs = pd.read_csv(OUT / "newruns_pairs.csv")
    st = pd.read_csv(OUT / "newruns_stability.csv").set_index(["model", "condition"])
    ag = pd.read_csv(OUT / "newruns_agreement.csv").set_index(["model", "condition"])
    rng = lambda v, nd=2: f"{min(v):.{nd}f}–{max(v):.{nd}f}"
    rows = []
    for label, base in [("GPT-5.2", "GPT-5.2 · effort none"), ("GPT-5.6 Luna", "GPT-5.6 Luna · effort medium")]:
        reps = [f"{base} · rep {k}" for k in (1, 2, 3)]
        for c in COND:
            w = wg[wg.model.isin(reps) & (wg.condition == c)]
            cr, bc = w[w.measure == "sensitivity crude"], w[w.measure == "sensitivity BCC only"]
            p = sig[sig.model.isin(reps) & (sig.condition == c) & (sig.metric == "sensitivity")].p_value
            pr = pairs[pairs.model.isin(reps) & (pairs.condition == c) & (pairs.sensitivity == "crude") &
                       (pairs.margin == 0.10)]
            exc = pr.groupby("model")["class"].apply(lambda x: (x == "exceeds margin").sum())
            eq = pr.groupby("model")["class"].apply(lambda x: (x == "equivalent").sum())
            s_, a_ = st.loc[(label, c)], ag.loc[(label, c)]
            rows.append({"Model": label, "Images": COND[c],
                         "Worst-group sens.": rng(cr.worst_group), "Sens. gap": rng(cr.max_minus_min),
                         "BCC-only gap": rng(bc.max_minus_min), "χ² p, sensitivity": rng(p, 3),
                         "Pairs exceeding ±10 pp": rng(exc, 0), "Pairs equivalent ±10 pp": rng(eq, 0),
                         "Same label in 3 runs": f"{s_.unanimous_all:.2f}", "Fleiss κ": f"{s_.fleiss_kappa:.2f}",
                         "Pair classes that change": int(s_.pairs_class_changes_across_repeats_10pp),
                         "Agreement with pilot run": f"{a_.earlier_mean:.2f} (re-runs: {a_.within_rerun_mean:.2f})"})
    ef = pd.read_csv(OUT / "newruns_effort.csv")
    ef = ef[ef["comparator (effort none)"] == "rep 1"]
    erows = [{"Images": COND[r.condition], "Measure": r.measure, "Effort none": f"{r.effort_none:.2f}",
              "Effort medium": f"{r.effort_medium:.2f}",
              "Difference (95% CI)": ci_str(r.difference, r.ci95_lo, r.ci95_hi)} for _, r in ef.iterrows()]
    au = pd.read_csv(OUT / "newruns_auroc.csv")
    au = au[au.contrast == "minus GPT-5.2 · effort none · rep 1"]
    au = au[au.unit == "GPT-5.2 · effort medium"]
    erows += [{"Images": COND[r.condition], "Measure": "AUROC", "Effort none": "", "Effort medium": "",
               "Difference (95% CI)": ci_str(r.auroc, r.ci95_lo, r.ci95_hi, 3)} for _, r in au.iterrows()]
    note = ("\n\nTop: ranges over three independent runs with the API-default reasoning effort (GPT-5.2: none; "
            "Luna: medium). 'Pair classes that change': tone pairs whose classification at ±10 pp (equivalent / "
            "exceeds / inconclusive) differs between runs. Agreement: mean per-lesion label agreement of the "
            "earlier pilot run with each re-run, and of re-runs with each other. Bottom: GPT-5.2 with reasoning "
            "effort set to medium (one run) minus effort none (repeat 1); paired stratified bootstrap. Percentile "
            "intervals for worst-group and gap statistics are approximate.")
    return ("## Table 4. Run-to-run variability and the effect of GPT-5.2's reasoning-effort setting\n\n" +
            to_md(pd.DataFrame(rows)) + "\n\n" + to_md(pd.DataFrame(erows)) + note)


REVISED = {  # display name -> (revised-prompt unit, original-prompt comparator unit)
    "GPT-5.2, effort none (default)": ("GPT-5.2 · effort none · revised prompt", "GPT-5.2 · effort none · rep 1"),
    "GPT-5.2, effort medium": ("GPT-5.2 · effort medium · revised prompt", "GPT-5.2 · effort medium"),
    "GPT-5.6 Luna": ("GPT-5.6 Luna · effort medium · revised prompt", "GPT-5.6 Luna · effort medium · rep 1"),
}


def table5():
    """Revised prompt (one run per model/effort): per-tone results, and paired contrasts with the original prompt."""
    pt = pd.read_csv(OUT / "newruns_per_tone.csv")
    wg = pd.read_csv(OUT / "newruns_worst_group.csv")
    sig = pd.read_csv(OUT / "newruns_significance.csv")
    pairs = pd.read_csv(OUT / "newruns_pairs.csv")
    au = pd.read_csv(OUT / "newruns_auroc.csv")
    pr = pd.read_csv(OUT / "newruns_prompt.csv")
    rows, crow = [], []
    for name, (rev, orig) in REVISED.items():
        for c in COND:
            t = pt[(pt.model == rev) & (pt.condition == c)].set_index("tone")
            w = wg[(wg.model == rev) & (wg.condition == c)].set_index("measure")
            p = sig[(sig.model == rev) & (sig.condition == c) & (sig.metric == "sensitivity")].p_value.iloc[0]
            cl = pairs[(pairs.model == rev) & (pairs.condition == c) & (pairs.sensitivity == "crude") &
                       (pairs.margin == 0.10)]["class"]
            a = au[(au.unit == rev) & (au.condition == c) & au.contrast.isna()].iloc[0]
            rows.append({"Model": name, "Images": COND[c],
                         **{f"Sens. tone {k}": f"{t.loc[str(k), 'sensitivity']:.2f}" for k in (1, 2, 3, 4, 5)},
                         "Spec. (all)": f"{t.loc['all', 'specificity']:.2f}",
                         "BCC-only worst group": f"{w.loc['sensitivity BCC only', 'worst_group']:.2f}",
                         "χ² p, sensitivity": f"{p:.3f}" if p >= 0.001 else "<0.001",
                         "Pairs exceed / equiv. ±10 pp": f"{(cl == 'exceeds margin').sum()} / {(cl == 'equivalent').sum()}",
                         "AUROC (95% CI)": ci_str(a.auroc, a.ci95_lo, a.ci95_hi, 3),
                         "ECE": f"{t.loc['all', 'ece']:.2f}"})
            d = pr[(pr.revised_unit == rev) & (pr.condition == c) & (pr.original_comparator == orig)].set_index("measure")
            ad = au[(au.unit == rev) & (au.condition == c) & (au.contrast == f"minus {orig}")].iloc[0]
            cell = lambda m: f"{d.loc[m, 'original']:.2f} → {d.loc[m, 'revised']:.2f}; " + \
                ci_str(d.loc[m, "difference"], d.loc[m, "ci95_lo"], d.loc[m, "ci95_hi"])
            crow.append({"Model": name, "Images": COND[c],
                         "Sensitivity": cell("sensitivity overall"), "Specificity": cell("specificity overall"),
                         "Worst-group sens.": cell("worst-group sensitivity"),
                         "Sens. gap": cell("sensitivity gap (max-min)"),
                         "BCC-only worst group": cell("BCC-only worst group"),
                         "AUROC difference": ci_str(ad.auroc, ad.ci95_lo, ad.ci95_hi, 3)})
    note = ("\n\nTop: revised prompt, one run each. Sensitivity point estimates by tone group (CIs in "
            "`analysis/outputs/newruns_per_tone.csv`). Pairs: crude-sensitivity tone pairs classified at ±10 pp "
            "(Newcombe intervals). ECE uses the confidence in the predicted label, derived from p_malignant. "
            "Bottom: original → revised prompt, same model, effort and lesions, with the paired difference "
            "(revised − original; 95% stratified bootstrap CI). Original-prompt comparator: run 1 for GPT-5.2 at "
            "default effort and for Luna. Intervals for worst-group and gap statistics are approximate.")
    return ("## Table 5. Revised prompt (malignancy defined; diagnosis and probability requested)\n\n" +
            to_md(pd.DataFrame(rows)) + "\n\n" + to_md(pd.DataFrame(crow)) + note)


def table_s4():
    """Diagnosis named by the model under the revised prompt, for histopathologically malignant lesions."""
    nd = pd.read_csv(OUT / "newruns_revised_named_dx.csv")
    inv = {v[0].replace(" · revised prompt", ""): k for k, v in REVISED.items()}
    nd = nd[nd.dx_group.isin(["BCC", "SCC", "melanoma"])].copy()
    nd["Model"] = nd.unit.map(inv)
    nd["Images"] = nd.condition.map(COND)
    nd["Tones 3–5"] = nd.tone3 + nd.tone4 + nd.tone5
    out = nd.rename(columns={"dx_group": "True diagnosis", "named": "Diagnosis named", "n": "n",
                             "called_malignant": "Called malignant",
                             **{f"tone{k}": f"Tone {k}" for k in (1, 2, 3, 4, 5)}})
    out = out[["Model", "Images", "True diagnosis", "Diagnosis named", "n", "Called malignant",
               "Tone 1", "Tone 2", "Tone 3", "Tone 4", "Tone 5", "Tones 3–5"]]
    out["Model"] = pd.Categorical(out.Model, list(REVISED))
    out = out.sort_values(["Model", "Images", "True diagnosis", "n"], ascending=[True, True, True, False])
    note = ("\n\nRevised prompt, malignant lesions only. The model's free-text diagnosis was mapped by keyword to "
            "melanoma, BCC, SCC (incl. Bowen's disease, keratoacanthoma), actinic keratosis, or other benign. "
            "'Called malignant' is the model's own label. The prompt defined actinic keratosis as benign.")
    return "## Table S4. Diagnoses named for malignant lesions under the revised prompt\n\n" + to_md(out) + note


def table_s5():
    """The original study's test (pairwise bootstrap on F1, BH-adjusted), re-implemented; also run on sensitivity."""
    sm = pd.read_csv(OUT / "f1test_summary.csv")
    units = {"Published (rebuilt from original Table 2)": "Original study, published results†",
             **{v: k for k, v in SOURCES["newruns"]["units"].items()},
             **{v[0]: k + ", revised prompt" for k, v in REVISED.items()}}
    rows = []
    for u, name in units.items():
        for c in COND:
            f = sm[(sm.unit == u) & (sm.condition == c) & (sm.metric == "F1")].iloc[0]
            s_ = sm[(sm.unit == u) & (sm.condition == c) & (sm.metric == "sensitivity")].iloc[0]
            rows.append({"Model": name, "Images": COND[c], "F1 range": f"{f.est_min:.2f}–{f.est_max:.2f}",
                         "F1 pairs significant (BH)": f"{int(f.sig_bh10)} / 10",
                         "Sensitivity range": f"{s_.est_min:.2f}–{s_.est_max:.2f}",
                         "Sensitivity pairs significant (BH)": f"{int(s_.sig_bh10)} / 10"})
    reps = sm[sm.unit.str.contains(r"effort (?:none|medium) · rep \d", regex=True) & (sm.metric == "F1")]
    rr = reps.assign(model=reps.unit.str.replace(r" · rep \d", "", regex=True)).groupby(["model", "condition"]) \
        .sig_bh10.agg(lambda s: f"{s.min()}–{s.max()}").reset_index()
    rep_txt = "; ".join(f"{r.model}, {COND[r.condition]}: {r.sig_bh10}" for _, r in rr.iterrows())
    note = ("\n\nPairwise bootstrap comparisons between tone groups, as described by the original study (its code "
            "was not released). Assumptions: lesions resampled within tone group, B = 10,000; two-sided percentile "
            "p-value; Benjamini–Hochberg over the 10 pairs per model and imaging condition; significance at 0.05. "
            "The original study tested F1 only; the sensitivity columns apply the same test to sensitivity. "
            "† Confusion matrices rebuilt from the published recall and specificity per tone group (these reproduce "
            "the published F1 and precision); the original study reported no significant F1 difference. "
            f"Range of F1 pairs significant over the three repeated runs: {rep_txt}. Results with a recentred "
            "bootstrap null, or BH over both conditions, are in `analysis/outputs/f1test_summary.csv`.")
    return "## Table S5. The original study's test, re-implemented\n\n" + to_md(pd.DataFrame(rows)) + note


def table_s6():
    """GPT-6 Astra on the 260 logged lesions and the 200 pilot lesions separately, next to all 460."""
    astra = "GPT-6 Astra · effort medium · 200 pilot + 260 new"
    pt = pd.concat([pd.read_csv(OUT / "newruns_per_tone.csv").query("model == @astra and lesion_set == 'all460'"),
                    pd.read_csv(OUT / "astra_subsets_per_tone.csv")])
    sig = pd.concat([pd.read_csv(OUT / "newruns_significance.csv").query("model == @astra and lesion_set == 'all460'"),
                     pd.read_csv(OUT / "astra_subsets_significance.csv")])
    au = pd.read_csv(OUT / "newruns_auroc.csv")
    au = pd.concat([au[(au.unit == astra) & au.contrast.isna()].assign(lesion_set="all460"),
                    pd.read_csv(OUT / "astra_subsets_auroc.csv")])
    pairs = pd.concat([pd.read_csv(OUT / "newruns_pairs.csv").query("model == @astra").assign(lesion_set="all460"),
                       pd.read_csv(OUT / "astra_subsets_pairs.csv")])
    pairs = pairs[(pairs.sensitivity == "crude") & (pairs.margin == 0.10)]
    names = {"all460": "All 460 (primary)", "logged260": "260 logged lesions", "pilot200": "200 pilot lesions"}
    rows = []
    for ls, name in names.items():
        for c in COND:
            t = pt[(pt.lesion_set == ls) & (pt.condition == c) & (pt.tone.astype(str) != "all")]
            p = lambda m: sig[(sig.lesion_set == ls) & (sig.condition == c) & (sig.metric == m)].p_value.iloc[0]
            a = au[(au.lesion_set == ls) & (au.condition == c)].iloc[0]
            pr = pairs[(pairs.lesion_set == ls) & (pairs.condition == c)]
            rows.append({"Lesions": name, "Images": COND[c], "Malignant per tone group": "/".join(map(str, t.n_mal)),
                         "AUROC (95% CI)": ci_str(a.auroc, a.ci95_lo, a.ci95_hi, 3),
                         "Sensitivity by tone": "/".join(f"{v:.2f}" for v in t.sensitivity),
                         "χ² p (sens.)": f"{p('sensitivity'):.3f}",
                         "Specificity by tone": "/".join(f"{v:.2f}" for v in t.specificity),
                         "χ² p (spec.)": f"{p('specificity'):.3f}",
                         "Called malignant": f"{t.ppr.min():.2f}–{t.ppr.max():.2f}",
                         "Sens. pairs equivalent (±10 pp)": f"{(pr['class'] == 'equivalent').sum()} / {len(pr)}"})
    note = ("\n\nGPT-6 Astra at medium reasoning effort. In the primary analysis, 200 lesions come from the earlier pilot "
            "run (AI-4AI Computer Vision Group 2), whose settings were not logged; the other 260 come from the logged "
            "December 2026 run. Values by tone are for tone groups 1–5. Each subset has its own stratified bootstrap "
            "(tone × diagnosis, B = 2,000; seeds 20261206 for the 260, 20261205 for the 200). Pair classification uses "
            "crude sensitivity and Newcombe intervals, as in Table 3. The two subsets contain different lesions, so a "
            "difference between them can reflect case mix as well as the run. Source: "
            "`analysis/outputs/astra_subsets_*.csv`.")
    return "## Table S6. GPT-6 Astra: logged lesions only\n\n" + to_md(pd.DataFrame(rows)) + note


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    for name, txt in [("table1_cohort", table1(truth)), ("table2_per_tone", table2()),
                      ("table3_fairness_tests", table3()), ("table4_repeats_effort", table4()),
                      ("tableS1_by_diagnosis", table_s1()), ("tableS2_pilot_per_tone", table2("pilot")),
                      ("tableS3_pilot_fairness_tests", table3("pilot")),
                      ("table5_revised_prompt", table5()), ("tableS4_revised_named_dx", table_s4()),
                      ("tableS5_original_test", table_s5()), ("tableS6_astra_logged", table_s6())]:
        (TABLES / f"{name}.md").write_text(txt + "\n")
    print(f"wrote paper tables to {TABLES}")


if __name__ == "__main__":
    main()
