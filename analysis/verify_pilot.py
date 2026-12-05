#!/usr/bin/env python3
"""
Phase 1 — verify the Group 2 pilot numbers from raw model outputs.

Reads only files already in the repo (no API calls) and writes:
  analysis/outputs/phase1_metadata_facts.csv    metadata facts: noted vs reproduced
  analysis/outputs/phase1_denominators.csv      rows / valid predictions per file x tone group
  analysis/outputs/phase1_metrics.csv           metrics per model x condition x lesion set (x tone)
  analysis/outputs/phase1_bootstrap.csv         paired bootstrap, Astra vs GPT-5.2 (200-lesion set)
  analysis/outputs/phase1_pilot_check.csv       every pilot number: noted vs reproduced, MATCH/MISMATCH
  analysis/outputs/phase1_verification.md       human-readable summary of all of the above

Conventions
  - Ground truth and tone are taken from milk10k_460_metadata.csv (dermoscopic row), NOT from the
    prediction files; the script checks that the two agree.
  - Tone = MILK10k `skin_tone_class` (0 darkest .. 5 lightest; 0 merged into 1). Not Monk, not Fitzpatrick.
  - Score for AUROC: P(malignant) = confidence if pred == "Malignant" else 1 - confidence
    (same as the original authors' summarize()).
  - Bootstrap: B = 2000, seed 20261204, lesions resampled with replacement within tone x label strata
    (keeps every tone group two-class, so per-tone AUROC is always defined), percentile 95% CI.

Run from anywhere:  python analysis/verify_pilot.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "outputs"
RAW = ROOT / "assessment-on-milk10k"

B = 2000
SEED = 20261204

# model label -> condition -> file.  The Luna derm_plus_clin file is named "gpt52_luna_..." on disk;
# it is ASSUMED to be Luna (NOTES.md Q2, unconfirmed). Its content differs from the GPT-5.2 file.
PRED_FILES = {
    "GPT-5.2": {
        "derm_only": RAW / "results_gpt52/gpt52_milk10k_derm_only_predictions.csv",
        "derm_plus_clin": RAW / "results_gpt52/gpt52_milk10k_derm_plus_clin_predictions.csv",
    },
    "GPT-5.6 Luna": {
        "derm_only": RAW / "result_gpt56luna/gpt56_luna_milk10k_derm_only_predictions.csv",
        "derm_plus_clin": RAW / "result_gpt56luna/gpt52_luna_milk10k_derm_plus_clin_predictions.csv",
    },
    "GPT-6 Astra": {
        "derm_only": RAW / "result_gpt6astra/gpt-6-astra_milk10k_derm_only_predictions.csv",
        "derm_plus_clin": RAW / "result_gpt6astra/gpt-6-astra_milk10k_derm_plus_clin_predictions.csv",
    },
}
TONES = [1, 2, 3, 4, 5]


# ---------------------------------------------------------------------------------------------
# Ground truth
# ---------------------------------------------------------------------------------------------
def load_truth() -> pd.DataFrame:
    m = pd.read_csv(ROOT / "milk10k_460_metadata.csv")
    derm = m[m.image_type == "dermoscopic"].copy()
    derm["order"] = np.arange(len(derm))  # file order (the eval scripts' --limit takes head(N) of this)
    derm["y"] = (derm.diagnosis_1 == "Malignant").astype(int)
    d2, d3 = derm.diagnosis_2.fillna(""), derm.diagnosis_3.fillna("")
    derm["dx_group"] = np.select(
        [d2.str.contains("Melanoma"), d3.str.contains("Basal cell"),
         d3.str.contains("Squamous|Keratoacanthoma"),
         d2.str.contains("Collision - At least one malignant"), d2.str.contains("Collision - Only benign")],
        ["melanoma", "BCC", "SCC", "collision_malignant", "collision_benign"], default="benign")
    derm.loc[(derm.y == 1) & (derm.dx_group == "benign"), "dx_group"] = "other_malignant"
    return derm.set_index("lesion_id")


def metadata_facts(truth: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(fact, noted, reproduced):
        rows.append({"fact": fact, "noted": noted, "reproduced": reproduced,
                     "match": "NEW (not in notes)" if noted == "not in notes"
                     else "MATCH" if str(noted) == str(reproduced) else "MISMATCH"})

    ids_pub = pd.read_csv(ROOT / "milk10k-460-image-ids.csv")
    ids_pub2 = pd.read_csv(RAW / "milk10k-460-image-ids.csv")
    meta = pd.read_csv(ROOT / "milk10k_460_metadata.csv")
    img_meta = pd.read_csv(ROOT / "milk10k_images_metadata.csv")
    add("lesions / images in subset", "460/920", f"{truth.shape[0]}/{meta.shape[0]}")
    same_ids = (set(ids_pub.isic_id) == set(meta.isic_id) == set(img_meta.isic_id) == set(ids_pub2.isic_id))
    add("image IDs identical across id list(s), metadata, image metadata", True, same_ids)
    j = meta.merge(img_meta, on="isic_id", suffixes=("", "_img"))
    same_dx = all((j[c].fillna("") == j[c + "_img"].fillna("")).all()
                  for c in ["diagnosis_1", "diagnosis_2", "diagnosis_3"])
    add("diagnoses identical across metadata sources", True, same_dx)
    img_dir = ROOT / "milk10k_images"
    if img_dir.exists():  # images are not distributed with the code; skip the check if not downloaded
        add("image files on disk", 920, len(list(img_dir.glob("*.jpg"))))

    ti = pd.read_csv(ROOT / "training_input.csv")
    raw_tone = ti[ti.isic_id.isin(meta.isic_id) & (ti.image_type == "dermoscopic")].skin_tone_class
    add("raw tone counts 0..5", "6/86/92/92/92/92",
        "/".join(str((raw_tone == t).sum()) for t in range(6)))

    def per_tone(mask):
        return "/".join(str(int(mask[truth.skin_tone_class == t].sum())) for t in TONES)

    add("malignant per tone 1-5", "38/48/48/48/48", per_tone(truth.y == 1))
    add("benign per tone 1-5", "54/44/44/44/44", per_tone(truth.y == 0))
    add("melanoma per tone 1-5", "16/29/4/1/5", per_tone(truth.dx_group == "melanoma"))
    add("BCC per tone 1-5", "20/17/30/37/37", per_tone(truth.dx_group == "BCC"))
    add("SCC (incl. in situ, KA) per tone 1-5", "1/2/14/10/6", per_tone(truth.dx_group == "SCC"))
    add("malignant collision lesions per tone 1-5", "1/0/0/0/0", per_tone(truth.dx_group == "collision_malignant"))
    add("benign collision lesions per tone 1-5", "not in notes", per_tone(truth.dx_group == "collision_benign"))
    sc = truth.diagnosis_confirm_type == "single contributor clinical assessment"
    add("single-contributor clinical assessment per tone 1-5", "20/8/6/4/6", per_tone(sc))
    add("single-contributor: benign/malignant", "42/2",
        f"{int((sc & (truth.y == 0)).sum())}/{int((sc & (truth.y == 1)).sum())}")

    full = pd.read_csv(ROOT / "milk10k.csv")
    fd = full[full.image_type == "dermoscopic"].merge(
        ti[ti.image_type == "dermoscopic"][["isic_id", "skin_tone_class", "site"]], on="isic_id")
    mel = fd.diagnosis_2.fillna("").str.contains("Melanoma")
    add("MILK10k lesions (dermoscopic rows)", 5240, fd.lesion_id.nunique())
    add("MILK10k melanomas at tone 1 / tone 0", "16/0",
        f"{int((mel & (fd.skin_tone_class == 1)).sum())}/{int((mel & (fd.skin_tone_class == 0)).sum())}")
    sub_mel_t1 = fd[mel & (fd.skin_tone_class == 1)].lesion_id
    add("subset uses all tone-1 melanomas", True, bool(sub_mel_t1.isin(truth.index).all()))

    sub_site = fd[fd.lesion_id.isin(truth.index)].set_index("lesion_id")
    acral = sub_site.site.isin(["hand", "foot"])
    add("acral (hand/foot) lesions in subset", 3, int(acral.sum()))
    tone_acral = truth.loc[acral[acral].index, "skin_tone_class"]
    add("acral lesions in tones 1-3", 0, int(tone_acral.isin([1, 2, 3]).sum()))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
# Predictions
# ---------------------------------------------------------------------------------------------
def load_preds(truth: pd.DataFrame):
    preds, denom = {}, []
    for model, conds in PRED_FILES.items():
        for cond, path in conds.items():
            raw = pd.read_csv(path)
            d = raw.set_index("lesion_id")
            valid = d.y_pred.isin(["Malignant", "Benign"]) & d.confidence.between(0, 1)
            t = truth.loc[d.index]
            truth_agree = bool(((d.y_true == "Malignant").astype(int) == t.y).all())
            tone_agree = bool((d.skin_tone_class == t.skin_tone_class).all())
            for tone in TONES + ["all"]:
                sel = (t.skin_tone_class == tone) if tone != "all" else pd.Series(True, index=t.index)
                expected = (truth.skin_tone_class == tone).sum() if tone != "all" else len(truth)
                denom.append({
                    "model": model, "condition": cond, "file": str(path.relative_to(ROOT)), "tone": tone,
                    "expected_lesions_460": int(expected), "rows": int(sel.sum()),
                    "valid_predictions": int((sel & valid).sum()),
                    "invalid_or_unparsed": int((sel & ~valid).sum()),
                    "duplicate_ids": int(d.index.duplicated().sum()) if tone == "all" else "",
                    "ids_not_in_metadata": int((~d.index.isin(truth.index)).sum()) if tone == "all" else "",
                    "y_true_matches_metadata": truth_agree if tone == "all" else "",
                    "tone_matches_metadata": tone_agree if tone == "all" else "",
                })
            d = d[valid].join(truth[["y", "dx_group", "order"]])
            d["pred"] = (d.y_pred == "Malignant").astype(int)
            d["p_mal"] = np.where(d.pred == 1, d.confidence, 1 - d.confidence)
            preds[(model, cond)] = d
    return preds, pd.DataFrame(denom)


def basic(y, pred, score):
    y, pred, score = np.asarray(y), np.asarray(pred), np.asarray(score)
    tp = int(((y == 1) & (pred == 1)).sum()); fn = int(((y == 1) & (pred == 0)).sum())
    fp = int(((y == 0) & (pred == 1)).sum()); tn = int(((y == 0) & (pred == 0)).sum())
    return {
        "n": len(y), "n_mal": tp + fn, "n_ben": tn + fp, "TP": tp, "FN": fn, "FP": fp, "TN": tn,
        "accuracy": (tp + tn) / len(y),
        "sensitivity": tp / (tp + fn) if tp + fn else np.nan,
        "specificity": tn / (tn + fp) if tn + fp else np.nan,
        "ppr": (tp + fp) / len(y),
        "f1": 2 * tp / (2 * tp + fp + fn) if tp else 0.0,
        "auroc": roc_auc_score(y, score) if len(set(y)) == 2 else np.nan,
    }


def metrics_table(preds, truth):
    astra_ids = preds[("GPT-6 Astra", "derm_only")].index
    sets = {"all460": truth.index, "astra200": astra_ids}
    rows = []
    for (model, cond), d in preds.items():
        for set_name, ids in sets.items():
            s = d.loc[d.index.intersection(ids)]
            if len(s) != len(ids):
                continue  # model was not run on the full set
            r = {"model": model, "condition": cond, "lesion_set": set_name, "tone": "all"}
            rows.append({**r, **basic(s.y, s.pred, s.p_mal)})
            for tone in TONES:
                st = s[truth.loc[s.index, "skin_tone_class"] == tone]
                rows.append({**r, "tone": tone, **basic(st.y, st.pred, st.p_mal)})
    m = pd.DataFrame(rows)
    # per-tone ranges (max - min across tone groups)
    per = m[m.tone != "all"].groupby(["model", "condition", "lesion_set"])
    rng = per.agg(**{f"{k}_tone_range": (k, lambda x: x.max() - x.min())
                     for k in ["auroc", "accuracy", "sensitivity", "specificity", "f1"]}).reset_index()
    return m, rng


# ---------------------------------------------------------------------------------------------
# Paired bootstrap on the 200 lesions run by every model
# ---------------------------------------------------------------------------------------------
def tone_auroc_range(y, s, tone):
    vals = [roc_auc_score(y[tone == t], s[tone == t]) for t in TONES]
    return max(vals) - min(vals)


def paired_bootstrap(preds, truth):
    rng = np.random.default_rng(SEED)
    rows = []
    ids = preds[("GPT-6 Astra", "derm_only")].index
    tone = truth.loc[ids, "skin_tone_class"].to_numpy()
    y = truth.loc[ids, "y"].to_numpy()
    strata = [np.flatnonzero((tone == t) & (y == c)) for t in TONES for c in (0, 1)]
    boot_idx = [np.concatenate([rng.choice(st, size=len(st), replace=True) for st in strata])
                for _ in range(B)]
    for cond in ["derm_only", "derm_plus_clin"]:
        for other in ["GPT-5.2", "GPT-5.6 Luna"]:
            sa = preds[("GPT-6 Astra", cond)].loc[ids, "p_mal"].to_numpy()
            so = preds[(other, cond)].loc[ids, "p_mal"].to_numpy()
            stats = {
                "auroc_diff_astra_minus_other": lambda i: roc_auc_score(y[i], sa[i]) - roc_auc_score(y[i], so[i]),
                "tone_auroc_range_diff_other_minus_astra":
                    lambda i: tone_auroc_range(y[i], so[i], tone[i]) - tone_auroc_range(y[i], sa[i], tone[i]),
            }
            for name, f in stats.items():
                point = f(np.arange(len(y)))
                bs = np.array([f(i) for i in boot_idx])
                rows.append({"comparison": f"GPT-6 Astra vs {other}", "condition": cond, "statistic": name,
                             "estimate": point, "boot_mean": bs.mean(), "boot_median": np.median(bs),
                             "ci_low": np.percentile(bs, 2.5),
                             "ci_high": np.percentile(bs, 97.5), "B": B, "seed": SEED,
                             "resampling": "lesions, stratified by tone x label", "n_lesions": len(y)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
# Pilot-number check
# ---------------------------------------------------------------------------------------------
# Each noted value: which quantity it most plausibly is, and its reported precision.
# Where our notes do not say which model/condition/set a value belongs to, every candidate is
# computed and the closest is reported; that is flagged as "AMBIGUOUS SOURCE".
NOTED = [
    ("GPT-5.2 accuracy, derm only (460)", 0.561, "accuracy", [("GPT-5.2", "derm_only", "all460")]),
    ("GPT-5.2 accuracy, derm + close-up (460)", 0.648, "accuracy", [("GPT-5.2", "derm_plus_clin", "all460")]),
    ("GPT-5.2 AUROC, same 200 lesions", 0.63, "auroc",
     [("GPT-5.2", c, "astra200") for c in ("derm_only", "derm_plus_clin")]),
    ("Astra AUROC, same 200 lesions", 0.79, "auroc",
     [("GPT-6 Astra", c, "astra200") for c in ("derm_only", "derm_plus_clin")]),
    ("Astra sensitivity", 0.96, "sensitivity", [("GPT-6 Astra", c, "astra200") for c in ("derm_only", "derm_plus_clin")]),
    ("Astra specificity", 0.40, "specificity", [("GPT-6 Astra", c, "astra200") for c in ("derm_only", "derm_plus_clin")]),
]
RANGE_NOTED = [("AUROC range across tone groups #1", 0.247), ("AUROC range across tone groups #2", 0.213),
               ("AUROC range across tone groups #3", 0.155)]


def decimals(x: float) -> int:
    s = f"{x}".rstrip("0")
    return len(s.split(".")[1]) if "." in s else 0


def pilot_check(metrics, ranges, boot):
    rows = []
    m = metrics[metrics.tone == "all"].set_index(["model", "condition", "lesion_set"])
    r = ranges.set_index(["model", "condition", "lesion_set"])

    def emit(label, noted, cands, ndp=None):
        ndp = ndp if ndp is not None else max(decimals(noted), 2)
        tol = 0.5 * 10 ** (-ndp) + 1e-12
        best = min(cands, key=lambda c: abs(c[1] - noted))
        status = "MATCH" if abs(best[1] - noted) <= tol else "MISMATCH"
        rows.append({"pilot_value": label, "noted": noted, "reproduced": round(best[1], 4),
                     "source_of_reproduced": best[0], "abs_diff": round(abs(best[1] - noted), 4),
                     "status": status, "ambiguous_source": len(cands) > 1,
                     "all_candidates": "; ".join(f"{k}={v:.3f}" for k, v in cands)})

    for label, noted, metric, keys in NOTED:
        emit(label, noted, [(" | ".join(k), m.loc[k, metric]) for k in keys])
    range_cands = [(" | ".join(k), v) for k, v in r["auroc_tone_range"].items()]
    for label, noted in RANGE_NOTED:
        emit(label, noted, range_cands, ndp=3)

    b = boot.set_index(["comparison", "condition", "statistic"])
    diff_cands = [(" | ".join(k) + f" [{col}]", b.loc[k, col]) for k in b.index
                  for col in ("estimate", "boot_mean", "boot_median")]
    # differences of the noted tone ranges taken across different lesion sets (GPT-5.2 on 460, Astra on 200)
    for c in ("derm_only", "derm_plus_clin"):
        diff_cands.append((f"range(GPT-5.2 {c} all460) - range(Astra {c} astra200)",
                           r.loc[("GPT-5.2", c, "all460"), "auroc_tone_range"]
                           - r.loc[("GPT-6 Astra", c, "astra200"), "auroc_tone_range"]))
    emit("GPT-5.2 vs Astra difference (unspecified statistic)", 0.077, diff_cands, ndp=3)
    bkeys = [(k, col) for k in b.index for col in ("estimate", "boot_mean", "boot_median")]
    best_key, _ = min(bkeys, key=lambda kc: abs(b.loc[kc[0], kc[1]] - 0.077))
    for bound, noted in [("ci_low", -0.13), ("ci_high", 0.26)]:
        emit(f"  95% CI {bound} of closest bootstrap statistic", noted,
             [(" | ".join(best_key) + f" [{bound}, B={B}]", b.loc[best_key, bound])], ndp=2)
    # sanity: the difference implied by the two noted AUROCs
    emit("Implied AUROC diff 0.79 - 0.63 (for reference)", 0.16,
         [(" | ".join(k), v) for k, v in b["estimate"].items() if k[2].startswith("auroc_diff")])
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------
def to_md(df: pd.DataFrame, floatfmt=3) -> str:
    d = df.copy()
    for c in d.columns:
        if d[c].dtype.kind == "f":
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:.{floatfmt}f}")
    head = "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns) + "\n"
    return head + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in d.itertuples(index=False))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    facts = metadata_facts(truth)
    preds, denom = load_preds(truth)
    metrics, ranges = metrics_table(preds, truth)
    boot = paired_bootstrap(preds, truth)
    check = pilot_check(metrics, ranges, boot)

    facts.to_csv(OUT / "phase1_metadata_facts.csv", index=False)
    denom.to_csv(OUT / "phase1_denominators.csv", index=False)
    metrics.merge(ranges, how="left").to_csv(OUT / "phase1_metrics.csv", index=False)
    boot.to_csv(OUT / "phase1_bootstrap.csv", index=False)
    check.to_csv(OUT / "phase1_pilot_check.csv", index=False)

    overall = metrics[metrics.tone == "all"][["model", "condition", "lesion_set", "n", "accuracy",
                                              "sensitivity", "specificity", "ppr", "f1", "auroc"]]
    pertone = metrics[metrics.tone != "all"].pivot_table(
        index=["model", "condition", "lesion_set"], columns="tone", values="auroc").reset_index()
    pertone.columns = [f"auroc_tone{c}" if isinstance(c, (int, np.integer)) else c for c in pertone.columns]
    pertone = pertone.merge(ranges[["model", "condition", "lesion_set", "auroc_tone_range",
                                    "sensitivity_tone_range"]])
    dsum = denom[denom.tone == "all"][["model", "condition", "rows", "valid_predictions",
                                       "invalid_or_unparsed", "duplicate_ids", "ids_not_in_metadata",
                                       "y_true_matches_metadata", "tone_matches_metadata"]]
    dtone = denom[denom.tone != "all"].pivot_table(index=["model", "condition"], columns="tone",
                                                   values="valid_predictions", aggfunc="sum").reset_index()
    md = [
        "# Phase 1 — pilot verification (generated by analysis/verify_pilot.py; do not edit by hand)\n",
        f"Bootstrap: B = {B}, seed = {SEED}, stratified by tone x label, percentile CI.\n",
        "Tone = MILK10k `skin_tone_class` (0 merged into 1), not Monk/Fitzpatrick.\n",
        "## 1. Pilot numbers: noted vs reproduced\n", to_md(check), "\n",
        "## 2. Metadata facts\n", to_md(facts), "\n",
        "## 3. Denominators (whole file)\n", to_md(dsum), "\n",
        "### Valid predictions per tone group\n", to_md(dtone), "\n",
        "## 4. Overall metrics\n", to_md(overall), "\n",
        "## 5. AUROC by tone group\n", to_md(pertone), "\n",
        "## 6. Paired bootstrap (200 lesions run by all three models)\n", to_md(boot), "\n",
    ]
    (OUT / "phase1_verification.md").write_text("\n".join(md))
    print((OUT / "phase1_verification.md").read_text())


if __name__ == "__main__":
    main()
