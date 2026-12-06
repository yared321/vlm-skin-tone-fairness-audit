# NOTES — skin-tone fairness audit (MILK10k)

Running log of decisions, open questions and contradictions. Newest entries at the bottom of each section.
Original pipeline: Frederickson, Adunyah & Wang (2026), Wang lab. Pilot runs and this audit: Group 2.

## 2026-12-04 — Phase 0 (orientation, no API calls)

### Inventory
- Original authors' code (tracked in git): `assessment-on-milk10k/milk10k_malignancy_eval.py`,
  `assessment-on-milk10k/milk10k_top3_eval.py`, ISIC/HAM scripts, Derm7pt/CNN scripts.
- Both MILK10k eval scripts carry **uncommitted local edits** (Group 2): paths, `load_dotenv`, `--model`/`--limit`
  args (malignancy), default model changed to `gpt-5.6-luna` (malignancy). Original default was `gpt-5.2`.
- Group 2 helpers (untracked): `build_milk10k_metadata.py`, `download_milk10k_460.py`.
- Data (untracked): `milk10k.csv`, `training_input.csv`, `milk10k-460-image-ids.csv`,
  `milk10k_460_metadata.csv`, `milk10k_images_metadata.csv`, `milk10k_images/` (920 files).
- Raw outputs (malignancy task), lesion-level, columns `y_pred, confidence` only (no raw text):
  | file | rows | notes |
  |---|---|---|
  | results_gpt52/gpt52_…derm_only | 460 | acc 0.561 |
  | results_gpt52/gpt52_…derm_plus_clin | 460 | acc 0.648 |
  | result_gpt56luna/gpt56_luna_…derm_only | 460 | acc 0.593 |
  | result_gpt56luna/**gpt52_luna**_…derm_plus_clin | 460 | acc 0.672 — filename says gpt52; see Q2 |
  | result_gpt6astra/gpt-6-astra_…derm_only | 200 | first 200 lesions of metadata order |
  | result_gpt6astra/gpt-6-astra_…derm_plus_clin | 200 | same 200 |
- Raw outputs (top-3 task): `assessment-on-milk10k/milk10k_top3_open_dx2_{derm_only,derm_plus_clin}.csv`
  (+ metrics.json) — model unknown; `results_astra_top3/…derm_only.csv` — 4 rows only.

### Contradictions with our notes
- "AUROC on the same 200 lesions": Astra has 200 lesions = the **first 200 rows** of the metadata file
  (`--limit 200`), not a designed or tone-balanced sample: tone 41/42/38/37/42, malignant 98/102.
- Not found anywhere: bootstrap code, AUROC CI code, tone-range / model-difference code, the pilot
  numbers themselves. Every pilot figure must be recomputed (Phase 1).
- `build_milk10k_metadata.py` calls `skin_tone_class` "MST" — wrong; it is MILK10k's own 0–5 scale.

### Open questions for Yared
- Q1. Official model IDs: code strings are `gpt-5.2`, `gpt-5.6-luna` (default), `gpt-6-astra` (inferred
  from filename = model tag). No logs, response objects, snapshot IDs or API dates saved. Confirm.
- Q2. `gpt52_luna_…derm_plus_clin_predictions.csv`: which model produced it? It differs from the GPT-5.2
  file (74% same labels, 9% same confidences), so it is probably Luna renamed by hand — please confirm.
- Q3. Root-level top-3 CSVs: error rows (404 "model `astra` does not exist") are interleaved every 3–4 rows
  with successful rows → looks like two concurrent runs appending to one file. Which model made the
  successful rows? Until answered, these top-3 files are excluded from analysis.
- Q4. Were any Astra/Luna runs restarted? The malignancy script has no resume and crashes on any failure,
  so a complete file implies one uninterrupted run, but we cannot verify.

## 2026-12-04 — Phase 1 (verification; no API calls)

Script: `analysis/verify_pilot.py` → `analysis/outputs/phase1_*.csv` + `phase1_verification.md`.
Truth and tone are taken from `milk10k_460_metadata.csv` (checked: they agree with every prediction file).
Bootstrap B = 2000, seed 20261204, lesions resampled within tone × label strata, percentile CI. Runtime ~2 min.

### Assumptions (pending Q1–Q4)
- `gpt52_luna_…derm_plus_clin` is treated as Luna (Q2 unanswered).
- Pilot values whose model/condition were not stated were matched to the closest of all candidates;
  the attribution is recorded in `phase1_pilot_check.csv` (`source_of_reproduced`, `all_candidates`).

### Results
- Denominators: 0 failed, unparsed, duplicated or out-of-range rows in all 6 files. GPT-5.2/Luna 92 per tone;
  Astra 41/42/38/37/42 (first 200 lesions).
- Metadata facts: 18/18 noted facts reproduce. NEW: 2 benign collision lesions (tones 3 and 5) in addition
  to the 1 malignant collision in tone 1; our notes mentioned only the malignant one.
- Reproduced (all derm-only): GPT-5.2 acc 0.561 / 0.648 (d+c); AUROC GPT-5.2 0.630, Astra 0.793 on the 200;
  Astra sens 0.959, spec 0.402.
- AUROC tone ranges 0.247 / 0.213 / 0.155 = GPT-5.2 derm-only (460) / Luna derm-only (460) /
  Astra derm-only (200). **Not like-for-like**: different lesion sets. On the same 200 lesions they are
  0.274 / 0.205 / 0.155.
- **MISMATCH: "difference 0.077 (95% CI −0.13 to 0.26)" cannot be reproduced.** No candidate statistic gives
  0.077: Astra−GPT-5.2 AUROC diff on the 200 is 0.164 (derm) / 0.113 (d+c); tone-range diffs 0.119 / −0.046;
  cross-set range diff 0.092. The CI width (~0.39) fits a tone-range-difference statistic, not an AUROC
  difference (our AUROC-diff CIs are ~0.12–0.13 wide). The nearest in shape is Luna-vs-Astra derm-only
  range difference (0.050, CI −0.126 to 0.239), which is a different comparison. Need the original pilot code.

### Observations to carry into Phase 2
- GPT-5.2 derm-only sensitivity by tone on our run: 0.789/0.812/0.333/0.354/0.292 (range 0.52), wider than
  the paper's reported 0.375–0.833 — our run is not the authors' run (acc 0.561 vs published 0.559).
  Tones 1–2 (most melanomas) have the HIGHEST sensitivity, tones 3–5 (mostly BCC/SCC) the lowest:
  case mix is a likely driver, which Phase 2 standardisation must test.
- Astra calls 77.5% of lesions malignant (derm-only) — high sensitivity is partly over-calling.
- Confidence values are coarse (GPT-5.2 range 0.56–0.87), so AUROC is built from few distinct scores.

## 2026-12-04 — Phase 2 (reanalysis of existing outputs; no API calls)

Scripts: `analysis/phase2_reanalysis.py`; single entry point `analysis/run_all.py` (Phase 1 + 2, ~2 min,
verified byte-identical on re-run). Tables: `analysis/outputs/phase2_*.csv`, `phase2_tables.md`.
One-page summary: `analysis/PHASE2_SUMMARY.md`.

### Decisions
- Bootstrap B = 2000, stratified by tone × diagnosis group (seeds 20261204 / 20261205), paired across models.
- Standardisation: pooled malignant mix (melanoma/BCC/SCC) of each lesion set; the single malignant collision is
  excluded. Specificity is standardised over nevus / benign keratinocytic / other benign.
- Added a **BCC-only** sensitivity analysis, because the standardisation cells are sparse (tone-4 melanoma n=1,
  tone-1 SCC n=1).
- **TOST decisions use Newcombe hybrid-score 90% intervals.** The bootstrap version is reported too, but it is
  degenerate when a group sits at 0% or 100% (common for Astra). It falsely declared "equivalence" before a
  boundary guard was added.
- Melanoma AUROC is reported only where there are ≥ 10 melanomas. Diagnosis cells use Clopper–Pearson intervals.
- No figures yet: matplotlib is not installed in `env/`. Installing it needs your OK.

### Headline (see summary)
- GPT-5.2 sensitivity gap 0.52 (0.79/0.81/0.33/0.35/0.29). Within BCC: 0.90 → 0.27. It survives standardisation (0.58).
- No tone pair is equivalent at 5 or 10 pp for any model. MDD ≈ 0.23–0.30. A 10 pp margin needs ~280–430
  malignant lesions per group.
- Astra: sensitivity uniform, specificity 0.21–0.60 (p = 0.025). The disparity shows up as over-calling.
- Contradiction with the paper: on OUR GPT-5.2 run, accuracy differs across tones (chi-square p = 0.001). Their
  run reported per-tone sensitivity 0.375–0.833 vs our 0.29–0.81. Run-to-run variability is material.

### Open questions (new)
- Q5. Are BCC subtype (pigmented?), anatomical site and contributing clinic available for MILK10k? They are the
  main remaining confounders of the within-BCC gap. `anatom_site_general` is missing for 173/460 lesions.
- Q6. Margin for pre-registration (5 vs 10 pp): this decides whether any feasible dataset can test equivalence.
- Q7. Should the authors' own per-lesion outputs be requested, to separate model behaviour from run-to-run noise?

## 2026-12-04 — Phase 3 (protocol draft)

Draft: `protocol/PREREGISTRATION_DRAFT.md` (OSF template). Not registered.
- Confirmatory decision rule: every tone pair is classed as *equivalent* (Newcombe 90% CI within ±M), *different
  by more than the margin* (Newcombe 95% CI outside ±M, Holm across pairs) or *inconclusive*. "All pairs
  equivalent" is an intersection-union test, so no multiplicity adjustment is needed.
- Phase 0–2 results are declared as seen before registration. H2/H3 are confirmatory only on new runs.
- Pre-specified lessons from Phase 2: Newcombe not bootstrap for proportion differences; standardise only if
  every cell has n ≥ 5; within-diagnosis analysis only if n ≥ 10 per group; melanoma rates only with ≥ 10 melanomas.
- Sample-size table added to `phase2_sample_size_generic.csv` (CI half-widths). Equivalence at 5 pp is
  infeasible on any listed dataset; 10 pp needs ~155–360 malignant lesions per group at sensitivity 0.7–0.9.
- Dataset facts for DDI / PAD-UFES-20 are from memory and marked [VERIFY]. Nothing has been downloaded.

### To do before code freeze (not yet implemented in analysis/)
- Three-way pair classification with Holm adjustment; minimum-cell rules; missing-data sensitivity analyses;
  a stability module (flip rate, Fleiss κ); a tolerant parser and raw-text logging in a NEW runner script
  (the original authors' scripts stay untouched).

### Decisions needed (PI)
- See the protocol, section 6: margin; models and IDs; datasets after licence checks; actinic-keratosis
  handling; repeated-runs subset size; whether to complete Astra on 460; temperature; P(malignant) prompt;
  contamination-probe design.

## 2026-12-04 — Decision: equivalence margin
- **M = 10 pp primary, 5 pp secondary** (PI decision). The protocol draft is updated to v0.2.
- Implication: on MILK10k (38–48 malignant per group) equivalence tests will be inconclusive unless the model's
  sensitivity is very high; worst-group sensitivity stays the primary estimate. Disparity ("different by more
  than the margin") is also judged at 10 pp.

## 2026-12-04 — Decision: no pre-registration; write a paper instead
- PI decision: the study will not be pre-registered. `protocol/PREREGISTRATION_DRAFT.md` is kept as a methods
  source and as the basis for the proposed audit protocol, not as a registration.
- Consequence: every analysis is exploratory / post hoc. The paper must not use "confirmatory" or "pre-specified"
  language. H1–H4 become research questions, and the 10 pp margin is reported as a choice made before writing,
  with 5 pp shown alongside so readers can judge sensitivity to the margin.
- Paper outline: `paper/OUTLINE.md`.

## 2026-12-04 — Paper: full research article, draft v0.1
- `paper/manuscript.md` (~2,500-word body + abstract). Tables are generated by `analysis/paper_tables.py`
  (now part of run_all) into `paper/tables/`. Every number was cross-checked against `analysis/outputs/`.
- New analysis in `paper_tables.py`: a three-way classification of tone pairs (equivalent / exceeds margin /
  inconclusive) with Newcombe intervals → `analysis/outputs/paper_pair_classification.csv`. Across 6 model ×
  condition cells × 10 pairs: 0 equivalent at 10 pp, 10 exceed (all GPT-5.2), 50 inconclusive.
- **Framing change:** on OUR GPT-5.2 run, even the χ² tests detect the gap (accuracy p = 0.001). So the paper's
  "not significant ≠ equal" example is Luna (accuracy p = 0.37, BCC range 0.57–0.94, nothing equivalent).
  The GPT-5.2 critique is "a sensitivity gap was visible but fairness was judged on accuracy/F1"
  — this needs checking against the published paper [VERIFY].
- Placeholders still in the text: authors, model IDs for Luna/Astra, run dates, repository URL, references
  ([CITE] markers; no references were invented), and the paper's reported per-tone sensitivity range.
- Figures are not made yet (matplotlib is not installed).

## 2026-12-04 — Runner + 60-call pilot (PI-approved)
- New runner `analysis/run_models.py` (the authors' scripts are untouched). It checks the original prompt
  against the authors' script, logs raw text, response id, the model snapshot returned, echoed settings and
  token usage for every attempt, and supports resume and per-repeat shuffling. `analysis/summarise_usage.py`
  summarises usage and projects cost.
- Pilot: 10 lesions (1 malignant + 1 benign per tone, seed 20261204; `analysis/runs/pilot_lesions.csv`)
  × 3 models × 2 conditions, original prompt, provider defaults. **60/60 ok on the first attempt; 0 parse failures.**
  Observed tokens: 34,680 input, 5,356 output. Logs: `analysis/runs/pilot/`.
- **Model IDs resolved (answers part of Q1):** `gpt-5.2` → snapshot `gpt-5.2-2025-12-11`. `gpt-5.6-luna` and
  `gpt-6-astra` return no dated snapshot (alias only), so their version cannot be pinned. Record the run date.
- **Finding: the default reasoning effort differs by model.** gpt-5.2 = "none"; Luna and Astra = "medium".
  Temperature 1.0 for all. So the model comparison so far is confounded with reasoning effort. Unknown whether
  the defaults were the same when the original runs were made.
- Run-to-run (pilot vs earlier runs, same lesions): 46/52 labels agree (88%). Luna derm+clin 7/10 agree — a small
  sample, but worth checking against Q2 (was that file really Luna?).
- Projection for Part A (3 repeats) + Part B (1 run), 460 lesions × 2 conditions per model: input ≈ 2.1 M tokens
  per model (6.4 M total); output ≈ 0.06 M (GPT-5.2), 0.64 M (Luna), 0.29 M (Astra). Cost needs current prices
  (not in repo). Time ≈ 4–5 h with 4 parallel workers, if rate limits allow.
- Revised prompt draft for review: `protocol/revised_prompt_draft.md` (not used yet).

## 2026-12-04 — Decision: reasoning effort = defaults + matched arm
- PI decision: Arm A uses provider defaults (recorded). A matched Arm M runs gpt-5.2 at effort "medium", sent
  explicitly, with the original prompt, 1 run, so GPT-5.2 can be compared with Luna/Astra at the same effort.
- Plan with commands and token projection: `protocol/rerun_plan.md`. A (8,280 calls) + M (920) + B (2,760) ≈
  6.9 M input / 1.2 M output tokens. Arm M output is a proxy (not yet measured).
- Dry runs of A and M pass. B can't be dry-run until the revised prompt is approved and added to the runner.
- Still blocking a paid run: per-token prices for a cost estimate, and PI approval of that estimate.

## 2026-12-04 — Prices and cost estimate (public OpenAI pricing pages)
- gpt-5.2 $1.75/$14; gpt-5.6-luna $0.20/$1.20; gpt-6-astra $10/$50 per 1M input/output tokens.
- Estimate: Arm A ≈ $31, M ≈ $3 (≤ $12), B ≈ $11.5 → **≈ $46 total (≤ ~$55)**. Pilot cost ≈ $0.22.
- Model facts from the pages (relevant to the paper): **Luna is a nano-tier, cost-optimised model** (not a larger
  successor), so "newer model" framing must be careful. GPT-5.2's default effort is "none". Astra does not support
  "none" (its minimum is "low"), so a fully effort-matched comparison at "none" is impossible.

## 2026-12-04 — Budget: $18.75 available → reduced plan, cap $15
- Plan v0.2 in `protocol/rerun_plan.md`: (1) gpt-5.2 + Luna × 3 repeats ($4.31); (2) Astra on its 260 unseen lesions
  ($5.01); (3) Arm M mini-pilot, then full M if ≤ $4 (~$3.18); (4) Arm B for gpt-5.2 + Luna only (~$1.87).
  ≈ $14.4 total. Dropped: Astra repeats, Astra in Arm B.
- Runner now has `--budget-usd` (hard stop; tested offline with a mock client) and logs the estimated cost per attempt.
  Lesion lists: `analysis/runs/astra_remaining_260.csv`; `analysis/runs/armM_minipilot_lesions.csv`
  (seed 20261205, 1 malignant + 1 benign per tone).
- Dry runs pass for steps 1–3. No paid calls have been made beyond the $0.22 pilot.

## 2026-12-04 — Re-run steps 1–3 complete (PI-approved; est. spend $12.24 total incl. pilot)
- armA_52_luna: 5,520/5,520 ok (1 transient 500 error, retried OK), $4.36. astra_rest: 520/520, $5.10.
  armM_minipilot 20/20, $0.05. armM: 920/920, $2.50. Dashboard said $9.72 left mid-run; reconcile at the end.
- Echoed settings: gpt-5.2 snapshot gpt-5.2-2025-12-11, effort none (Arm A) / medium (Arm M); Luna, Astra effort
  medium; temperature 1.0 everywhere.

### First look (preliminary: point estimates only, no CIs yet)
- **GPT-5.2 default (effort none) replicates in all 3 repeats.** Dermoscopy sensitivity 0.79–0.82 in tones 1–2 vs
  0.25–0.38 in tones 3–5; BCC-only gap 0.65–0.72. Accuracy 0.557–0.563 (published 0.559). Close-up: acc
  0.633–0.661 (published 0.609).
- **GPT-5.2 at effort medium changes the picture.** Sensitivity 0.50 → 0.80, gap 0.52 → 0.27 (dermoscopy) and
  0.41 → 0.15 (close-up). Specificity falls 0.61 → 0.40. A tone 3–4 BCC deficit remains (0.57/0.65 vs 1.00/0.94).
  So much of GPT-5.2's gap is tied to the default "none" reasoning setting / conservative operating point. This
  is a major finding for the paper: the fairness result depends on an undocumented API default.
- Luna replicates (gap 0.21–0.29 dermoscopy; BCC gap 0.37–0.40).
- Astra on all 460 (200 old + 260 new): sensitivity 0.90–0.96 per tone, BCC 0.93–1.00; specificity 0.23–0.57 —
  the over-calling pattern holds on the balanced set.
- Stability: identical label in all 3 repeats for 84% (GPT-5.2) and 73–79% (Luna) of lesions.
- Next: add a new-runs module to analysis/ (CIs, majority vote, Fleiss κ, Arm M vs A), then revise the manuscript.

## 2026-12-04 — New-runs analysis with CIs (`analysis/new_runs_analysis.py`, now in `run_all.py`)
- Units: GPT-5.2 effort none (reps 1–3 + majority), Luna effort medium (reps 1–3 + majority), GPT-5.2 effort medium
  (Arm M, single run), Astra (200 pilot + 260 new; two run dates). Same bootstrap weights as Phase 2 (B = 2000,
  seed 20261204), so all contrasts are paired. Outputs `analysis/outputs/newruns_*.csv`, `newruns_tables.md`.
  Deterministic (byte-identical on rerun). Runs in ~3 s.
- Sanity check vs first look: GPT-5.2 none rep 1 dermoscopy 0.79/0.81/0.31/0.33/0.33 ✓; Arm M overall 0.80 ✓.
- **GPT-5.2 effort none (dermoscopy):** worst-group sensitivity 0.25–0.31 across repeats; gap 0.50–0.57; BCC-only
  gap 0.65–0.72. 6/10 tone pairs exceed the 10 pp margin in every repeat, 0 equivalent. χ² p < 0.001 in all repeats.
- **Effort medium − none (paired, vs majority of 3, dermoscopy):** sensitivity +0.30 (0.24 to 0.36); specificity
  −0.23 (−0.29 to −0.17); worst-group +0.40 (0.25 to 0.54); gap −0.27 (−0.45 to −0.12); BCC gap −0.25
  (−0.47 to −0.12). Close-up: gap −0.22 (−0.39 to −0.07). Same direction against each single repeat.
- **Effort medium still not shown fair:** dermoscopy worst group 0.67 (tone 4), gap 0.27 (0.19–0.44), BCC-only
  worst 0.57 (tone 3), 1/10 pairs exceed 10 pp, 0 equivalent; χ² sensitivity p = 0.001. Close-up: gap 0.15,
  0 exceed, 0 equivalent, χ² p = 0.35 → the "no significant difference" trap again.
- **Luna:** dermoscopy gap 0.21–0.29, BCC gap 0.37–0.40; close-up 0/10 pairs equivalent and 0 exceed in all
  repeats (all inconclusive), χ² sensitivity p 0.11–0.52 → textbook "not significant ≠ equivalent".
- **Astra (460):** sensitivity 0.90–0.96 per tone; the only unit with any equivalent pairs (3/10 at 10 pp,
  dermoscopy, tones 3–5 each 46/48; and BCC 4 vs 5, 37/37 each, close-up). Specificity 0.23–0.57; χ² p = 0.008.
- **Stability:** unanimous label in 3 repeats: GPT-5.2 84%/84% (κ 0.79/0.78), Luna 79%/73% (κ 0.66/0.62).
  Flip rate highest in tone 3 for every model × condition. Per-tone sensitivity range across repeats ≤ 0.15.
  Tone-pair classes (10 pp) change across repeats for 4/10 pairs (GPT-5.2 close-up) and 2/10 (Luna dermoscopy).
- **Earlier Group 2 run vs re-runs:** label agreement GPT-5.2 0.875 dermoscopy, 0.870 close-up (within re-runs 0.89–0.90); Luna dermoscopy
  0.84 (0.86); Luna close-up 0.82 (0.82). The "gpt52_luna_…derm_plus_clin" file agrees with Luna re-runs as well
  as Luna re-runs agree with each other — consistent with it being Luna (Q2), but not proof.
- Caveats: percentile CIs for worst group / gap are biased (min/max); majority-vote calibration not interpreted;
  Astra mixes two run dates; no multiplicity correction over the 10 pairs.

## 2026-12-04 — Manuscript revised to draft v0.2 (`paper/manuscript.md`; v0.1 kept as `manuscript_v0.1.md`)
- Primary analysis is now the logged Dec 2026 re-runs; the earlier Group 2 run is reproducibility check + Tables S2–S3.
  Main estimate for 3-run models = repeat 1 (first run, not chosen on results); ranges in Table 4.
- New sections: 3.1 reproduction and run-to-run variability; 3.4 reasoning effort as a hidden variable. Astra now
  on 460 lesions. Box 1 gains items on repeated runs and on reporting every returned inference setting.
- `paper_tables.py` refactored: SOURCES config ("newruns" primary, "pilot" supplementary). New Table 4
  (repeats + effort contrast), Tables S2–S3 (earlier run). `new_runs_analysis.py` gains `newruns_auroc.csv`
  (bootstrap AUROC + paired contrasts). run_all order: verify → phase2 → new runs → paper tables. Deterministic.
- Headline counts (80 primary crude pairs at ±10 pp): 3 equivalent (all Astra dermoscopy), 14 exceed
  (GPT-5.2 default 11, medium 1, Luna 2), 63 inconclusive. AUROC medium − none (GPT-5.2): +0.037 (0.001–0.077)
  dermoscopy → effort mainly moves the threshold.
- Open for the manuscript: authors, journal, references [CITE], [VERIFY] published per-tone sensitivity
  0.375–0.833, earlier-run date, Luna/Astra snapshot (alias only), revised-prompt arm (not run), figures (needs
  matplotlib approval).

## 2026-12-04 — Figures (PI approved installing matplotlib 3.11.2 into env/; added to requirements.txt)
- `analysis/figures.py` → `paper/figures/fig1–fig5` (.png 300 dpi + .pdf), drawn only from analysis/outputs CSVs;
  now last step of `run_all.py`. Palette: reference categorical slots 1–3 (blue/orange/aqua), validated all-pairs
  (CVD ΔE 12.6, normal ΔE 23.0); orange/aqua < 3:1 contrast on white → every series also has its own marker shape
  plus a legend, and each figure has a matching table.
- Fig 1 sens/spec by tone (4 models × 2 conditions); Fig 2 GPT-5.2 crude/BCC/standardised, none vs medium;
  Fig 3 pairwise Newcombe 90% CIs vs ±5/±10 bands; Fig 4 three repeats; Fig 5 MDD and equivalence n.
- Manuscript figure list updated to the files.

## 2026-12-04 — Arm B (revised prompt) started
- PI decisions on `protocol/revised_prompt_draft.md`: (1) name actinic keratosis as Benign ("Everything else,
  including actinic keratosis, is Benign."); (2) return both `pred` and `p_malignant` (+ `diagnosis`); (3) run at
  default effort for both models AND gpt-5.2 at medium.
- Runner: `PROMPTS["revised"]`, image labels before each image in the two-image condition, strict JSON-schema
  output (`REVISED_SCHEMA`), parser stores p_malignant in `confidence` and the diagnosis string. Original-prompt
  check unchanged. Parser unit-checked offline; dry run builds 1,840 requests.
- Mini-pilot (10 pilot lesions × 3 configs × 2 conditions = 60 calls): 60/60 ok; spend $0.04 (5.2 none + Luna,
  40 calls) + $0.08 (5.2 medium, 20 calls). Projected: default arm ≈ $1.85; 5.2 medium arm ≈ $3.70 (not $2.50:
  the diagnosis field adds reasoning tokens) → asked PI before running medium.
- Observation (pilot, not analysed): several malignant lesions were named "Actinic keratosis" and therefore called
  Benign — because the prompt now names AK as benign. Check in the full run which MILK10k diagnoses these are
  (likely SCC in situ). Relevant when interpreting Arm B.
- Full default arm (`armB`, 1,840 calls, cap $2.50) running in background.

## 2026-12-04 — Arm B (revised prompt) complete and analysed
- armB (gpt-5.2 none + Luna): 1,840/1,840 ok, est. $2.06. armB_medium (gpt-5.2 medium): 920/920 ok, est. $3.97.
  Mini-pilots $0.12. **Estimated total spend now ≈ $18.39 of $18.75** — reconcile with dashboard; no budget left.
- Analysis added to `new_runs_analysis.py`: units "… · revised prompt"; `newruns_prompt.csv` (paired revised −
  original), revised AUROC contrasts, `newruns_revised_named_dx.csv` (named diagnosis by true group × tone),
  `newruns_revised_disagreement.csv` (pred vs p_malignant: 0–2 of 460).
- **Result: the revised prompt did not remove the tone gap; with the close-up it made it worse.**
  - Every model shifted toward Benign: specificity up (+0.13 to +0.27), sensitivity down, except GPT-5.2 effort
    none with dermoscopy (sens 0.50 → 0.63, +0.12 [0.07, 0.18]; gap 0.50 → 0.33, −0.17 [−0.35, −0.03]).
  - With the close-up: GPT-5.2 medium worst-group sens 0.75 → 0.31 (−0.44 [−0.58, −0.31]), gap 0.15 → 0.40,
    BCC-only worst 0.73 → 0.23. Luna close-up worst group 0.73 → 0.42.
  - AUROC barely changed (−0.04 to +0.01) → again a threshold / labelling shift, not ranking.
  - No tone pair equivalent at ±10 pp in any revised unit.
- **Mechanism visible through the diagnosis field:** missed BCCs were mostly *named actinic keratosis*, almost all in
  tones 3–5 — close-up: GPT-5.2 medium 50/141 BCCs named AK (46 in tones 3–5); GPT-5.2 none 32 (31); Luna 51 (46).
  SCCs also named AK (14–19 with close-up). Every lesion named BCC/SCC/melanoma was called Malignant: the label
  follows the named diagnosis, so these misses are recognition errors (BCC → AK), not definition errors.
- **Confound (must be reported):** the prompt told the model AK is Benign (PI decision on my recommendation). This
  converts every "AK" naming into a Benign call, so it may have caused part of the sensitivity drop. The original
  prompt did not ask for a diagnosis, so we cannot tell whether the BCC→AK confusion existed before. Separating
  the two would need another arm without the AK sentence (≈ $2–6) — no budget left.
- Calibration worse with p_malignant (overall ECE 0.14–0.22 vs 0.05–0.13).

## 2026-12-04 — Manuscript v0.3: revised-prompt results added
- `paper/manuscript.md` is now v0.3; v0.2 is kept as `paper/manuscript_v0.2.md`.
- Added: abstract bullet; Methods 2.2 "Revised prompt" paragraph and 2.3 "Prompt" outcome; Results 3.9; Discussion
  paragraph "Prompt wording as a second hidden variable"; Box 1 item 8 now includes the full prompt text;
  Limitations entry on the revised prompt (one run, Astra not run, several changes at once, AK-is-benign confound).
  Removed the "[NOTE: revised-prompt arm not run]".
- New tables from `analysis/paper_tables.py`: `table5_revised_prompt.md` (per-tone results + paired contrasts with
  the original prompt) and `tableS4_revised_named_dx.md` (diagnosis named for malignant lesions, by tone).
- Corrections to my earlier chat summary, found while writing:
  - The 460-lesion subset contains NO actinic keratoses (checked `milk10k_460_metadata.csv`), so every "actinic
    keratosis" name was a misdiagnosis. I removed an unverified sentence claiming MILK10k labels AK benign.
  - AK was the main wrong name for missed BCCs only for Luna (42/45, 51/61) and GPT-5.2 medium (33/56, 50/73).
    For GPT-5.2 at default effort, other benign names outnumbered AK (36 vs 22 dermoscopy; 40 vs 32 close-up).
  - AUROC: one revised-prompt contrast excluded zero (GPT-5.2 default, close-up: −0.042, −0.076 to −0.005).
- Every number in 3.9 checked against `analysis/outputs/newruns_*.csv`; `run_all.py` re-run, exit 0.
- No figure added for the revised prompt (Table 5 covers it). No API calls.

## 2026-12-05 — Manuscript: author, pilot details, references
- Author line: "Yared Solomon, Research Fellow"; affiliation/contact on hold (user). Repository URL and other
  acknowledgements on hold (user).
- Earlier (pilot) run: user says it was run about three months before the re-runs (≈ September 2026; exact date
  not recorded), and confirms the Luna close-up file came from Luna. Methods now credit the pilot to AI-4AI
  Computer Vision Group 2; Acknowledgements credit the original pipeline to Frederickson/Adunyah/Wang.
- Luna/Astra snapshot note turned into a plain statement (user: "Okay").
- References: user said "go with what you have". Added a numbered list (11 entries). Sources are marked:
  *(repo)* = DOI/PMID from the original README (refs 1, 2, 3, 7, 11; titles/authors of 1–2 NOT in README, left as
  placeholders); *(memory)* = written without lookup (refs 4, 5, 6, 8, 9, 10) — must be verified before submission.
  Pigmented-BCC claim in Discussion still uncited.
- [VERIFY] 0.375–0.833 still open: user will share the original paper.

## 2026-12-05 — Checked against the original paper (Frederickson et al. 2026, PDF supplied by user)
- [VERIFY] resolved: Table 2 "recall", dermoscopy 0.789/0.833/0.396/0.375/0.479 (range 0.375–0.833 ✓);
  close-up 0.737/0.729/0.500/0.458/0.521. Added both rows to Results 3.2.
- CORRECTION: the original study did NOT use χ². It used pairwise bootstrap comparisons of F1 score between tone
  groups with Benjamini–Hochberg adjustment. Manuscript now calls χ² "a conventional significance test" and
  describes the original test; "standard test/approach" wording removed. We did not replicate their F1 test.
- Published overall (dermoscopy): sensitivity 0.565, specificity 0.552, accuracy 0.559. Our run 1: 0.50 / 0.61,
  same accuracy. Now stated in 3.2.
- The paper excluded "indeterminate epidermal proliferation" lesions; in milk10k.csv every Indeterminate lesion is
  "Solar or actinic keratosis" → explains why the 460 contain no AK. Stated in 2.1.
- The paper calls diagnoses histopathology-confirmed; 44 of 460 are not (diagnosis_confirm_type). Stated in 2.1.
- The paper reports no temperature or reasoning setting, and says it did not assess calibration or thresholds.

## 2026-12-05 — Original study's F1 test re-implemented (`analysis/original_f1_test.py`)
- Their code for the test is not in the repo; the paper gives no B, resampling scheme or p formula. Assumptions:
  resample within tone group, B = 10,000, seed 20261205, two-sided percentile p, BH over 10 pairs per
  model × condition. Sensitivity checks: recentred null; BH over 20 pairs. Also run on sensitivity.
  Added to run_all (after new_runs_analysis). Outputs: `f1test_pairs.csv`, `f1test_summary.csv/.md`;
  paper Table S5 (`tableS5_original_test.md`).
- VALIDATION ON PUBLISHED DATA FAILED TO REPRODUCE THEIR RESULT: confusion matrices rebuilt from their Table 2
  (recall × n_mal, specificity × n_ben per tone) reproduce published F1 and precision exactly. Our test finds
  4/10 significant F1 pairs for dermoscopy (e.g. tone 2 F1 0.721 vs tone 4 0.400, adj p < 0.001); 0/10 with
  close-up. Alternatives: 4 (recentred), 2 (BH over 20). Paper reports none significant. Possible
  cause: undocumented implementation details. Worth raising with the original authors before submission.
- Our runs under their test (F1, BH10): GPT-5.2 default fails every run (derm 5–6/10, close-up 1–6/10);
  GPT-5.2 medium, Luna (all reps), Astra pass in both conditions. Same test on sensitivity, dermoscopy: Luna rep 1
  6/10, GPT-5.2 medium 4/10 → F1 hides sensitivity gaps.
- Manuscript: Methods 2.3, Results 3.2 and 3.5, abstract bullet, Limitations, table list updated.

## 2026-12-05 — Email draft, trim, commit
- Draft (unsent) email to the corresponding author (address from the paper's correspondence box):
  `paper/correspondence/email_to_original_authors_DRAFT.md`. Asks how the F1 bootstrap test was run.
- Removed the uncited pigmented-BCC claim from the Discussion.
- Manuscript trimmed to v0.5: abstract 750 → ~370 words, main text ~5,700 → ~3,300 (token count). Detailed methods
  moved to `paper/supplementary_methods.md`; full v0.4 kept as `paper/manuscript_v0.4_untrimmed.md`. Every number in
  the trimmed text checked against v0.4 (only new figure: 9,720 = 6,960 + 2,760 calls).
- Committed on new branch `skin-tone-reanalysis` (commit f9ee9e1). Added .gitignore (.env, milk10k_images/,
  __pycache__). Scanned all committed files for .env key values: none. The two pre-existing modifications to
  `assessment-on-milk10k/milk10k_*_eval.py` were left uncommitted (authors' code; ask user). Not pushed.
- 2026-12-05: committed Group 2's pilot adaptations to the two original eval scripts as a separate commit (user approved).
- 2026-12-05: committed Group 2's pilot adaptations to the two original eval scripts as a separate commit (user approved).

## 2026-12-05 — References verified; actual spend
- Refs 1, 2, 4, 5, 6, 8, 9, 10 verified via PubMed E-utilities and Crossref. All memory-written details (refs 4–10)
  matched; DOIs and PMIDs added. Refs 1–2 completed: Shifai et al. 2024 (PMID 38244612), Sattler et al. 2025
  (PMID 40117499); DOI–PMID pairings confirmed. Ref 10 erratum noted. Ref 3 is from the README only; ref 11
  (MILK10k) still needs a formal citation.
- Actual OpenAI spend (user, dashboard): $18.75, the whole credit. My token-based estimate (≈ $18.39) was ~$0.36 low.
- Ref 3 verified (PMID 41374433, Diagnostics (Basel) 2025;15(23):3052; all 7 authors match).
- Ref 11: ISIC page gives dataset DOI 10.34970/648456, attribution "MILK study team", CC-BY-NC, but its
  "How to cite" section is empty and no year is shown. It names the describing paper, now ref 12: Tschandl P et al.
  (12 authors, checked directly on Crossref), J Invest Dermatol 2026;146(2):357–364.e7, doi:10.1016/j.jid.2025.06.1594.
  PubMed lookup for ref 12 returned nothing (rate-limited), so no PMID. Methods 2.1 now cites [11, 12].
- 2026-12-05: author block set: AI-4AI Computer Vision Group, African Institute for Artificial Intelligence (AI-4AI), Addis Ababa, Ethiopia; correspondence yaredyaya16@gmail.com (user-provided). Institute name from fellowship listings (aggregator sites), not the official site. Phone number deliberately not put in any file.
- 2026-12-05: affiliation corrected from the institute's own site (ai-4ai.org, About/Contact): The African Institute for Artificial Intelligence, registered in Ghana, location North Legon, Ghana; user says Accra. Affiliation now 'North Legon, Accra, Ghana'; the author's own city (Addis Ababa, Ethiopia) moved to the correspondence line.
- 2026-12-05: user confirmed the group name 'AI-4AI Computer Vision Group' with the coordinator. Acknowledgements: advisor Dr Uche Onyekpe added (user).
- Acknowledgement wording updated: Dr Onyekpe advises, and will review, comment on and approve the draft before submission (user).
- 2026-12-05: manuscript and supplementary methods switched from 'we/our' to 'I/my' (user: single author, 'make it I for now'); 26 changes, no verb changes needed. Revisit once a journal is chosen.
- 2026-12-05: published a clean copy (own work only, plus NOTES.md; no original authors' code, no correspondence draft) to the private repo https://github.com/yared321/vlm-skin-tone-fairness-audit (fresh history). Fixed reproducibility: PDF figures now byte-identical across runs; the image-count check is skipped when images are absent. Repo URL added to the manuscript.
- 2026-12-05: Word export for Dr Onyekpe's review: paper/export_docx.py (pandoc) builds paper/manuscript_for_review.docx with main text, Tables 1–5, Figures 1–5, Supplementary Methods and Tables S1–S5 (A4, 8 pt table text). Fixed Table 3/S3 captions: 'standard fairness test' -> 'conventional significance test (χ²)', to match the correction that the original study used an F1 test.
- 2026-12-05: reviewer point (via another Claude review): Astra's 460 mixes 200 lesions from the unlogged pilot run with 260 logged ones. Added a free sensitivity analysis instead of a re-run (re-run ~$3.92; no credit). New `analysis/astra_logged_check.py` (in run_all) re-analyses Astra on the 260 logged lesions (bootstrap seed 20261206) and the 200 pilot lesions (seed 20261205) separately → `analysis/outputs/astra_subsets_*.csv`, Table S6. Dermoscopy, logged 260: AUROC 0.776 (0.726–0.823), sensitivity 0.89/0.87/0.96/0.97/0.92 (χ² p = 0.558), specificity 0.61/0.58/0.22/0.38/0.44 (p = 0.030), called malignant 0.57–0.87. Pilot 200: specificity p = 0.025. No equivalent pair in either subset (vs 3 in the full 460), so equivalence depends on the full sample. Diagnosis-standardised measures are undefined in the subsets (empty tone × diagnosis cells). Results 3.6, Limitations and the table list updated; Table S6 added to the Word export.
- 2026-12-06: credit correction (user): the earlier pilot run was the user's own work; no one from Group 2 helped. Earlier entries in this log that credit "Group 2" for the pilot, helpers or audit refer to the user. Reworded in manuscript (Methods 2.x, Acknowledgements), supplementary methods S3, README, preregistration draft, table notes (S2, S6) and code comments. Old drafts (manuscript_v0.1/v0.2/v0.4, OUTLINE, PHASE2_SUMMARY) left as history. Only wording changed in regenerated outputs.
- 2026-12-06: added back matter to the manuscript (user's draft, corrected): Use of AI tools, Funding, Competing interests, Ethics, Author contributions. Fixes: numbers claimed regenerated "from the model outputs in the repository" (not "logged": the pilot was unlogged; Table S5 rebuilds published results); cost stated as US$18.75 for the Dec 2026 runs; "de-identified" dropped (unverified); sentence on sending images to the OpenAI API added; Group 2 removed from contributions. [NOTE]s left for: claude.ai/November dates, "unpaid", who paid. Data availability now says full logs exist only for the Dec 2026 runs.
- 2026-12-06: back matter filled in (user): API costs paid by the author; fellowship unpaid; AI assistant used only through Claude Code in December 2026; the earlier pilot run was done without AI assistance.
