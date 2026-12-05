# Paper outline (draft v0.1, 2026-12-04)

Built only from existing outputs: Phases 0–2, no new API runs. All analyses are post hoc / exploratory; the
study was not pre-registered. Every number cited must come from `analysis/outputs/` (regenerate with
`python analysis/run_all.py`).

## Working title
"Tone-balanced and not significant is not fair: a reanalysis of vision-language model skin-cancer
discrimination across skin tones"

## Core claim (one sentence)
The standard way to audit skin-tone fairness (balance counts per tone group, then find no significant
difference) let a 50-percentage-point within-diagnosis sensitivity gap pass as "stable". A short set of
fixes changes the conclusion: worst-group sensitivity, within-diagnosis comparison, equivalence testing,
power reporting, and specificity and calibration by tone.

## Format options (choose one)
- **A. Full methods/research article** (~3,500–4,500 words, 4–5 figures). The audit protocol is a reusable
  contribution and all three models are included. Suits a digital-health or dermatology-AI journal.
- **B. Commentary / letter** to the original journal (~1,000–1,500 words, 1 figure). Focused on GPT-5.2 and
  the original claim. Faster; contribution limited to the critique.

## Structure (format A)
1. **Introduction**
   - VLMs are being proposed for skin-lesion triage.
   - Fairness across skin tone matters because of under-representation in training data.
   - Audits commonly rely on balanced counts plus a null test.
   - The Frederickson et al. (2026) result, presented respectfully; their pipeline enabled this work.
2. **Methods**
   - Data: MILK10k 460-lesion subset; the tone label (image-estimated, 0–5, not Monk / not Fitzpatrick);
     diagnosis mix by tone (Table 1).
   - Models and runs: GPT-5.2 (Group 2 rerun of the authors' code), "Luna" and "Astra". IDs, run dates and
     settings are needed (see blockers). Astra covers 200 lesions.
   - Prompt and parsing: authors' code, unchanged except paths and the model argument.
   - Outcomes: sensitivity, specificity, positive-prediction rate, AUROC, ECE.
   - Statistics: Clopper–Pearson / Newcombe intervals; bootstrap B = 2000 for non-proportion statistics; TOST at
     10 pp (5 pp alongside); minimum detectable difference; direct standardisation; within-BCC analysis.
3. **Results**
   - R1: reproduction (accuracy 0.561 / 0.648 vs published 0.559 / 0.609).
   - R2: hidden sensitivity gap (GPT-5.2: 0.79 / 0.81 / 0.33 / 0.35 / 0.29) while specificity does not differ.
   - R3: case mix does not explain it (BCC-only 0.90 → 0.27; standardised gap 0.58).
   - R4: "not significant" ≠ "equal" (Luna close-up: p = 0.19, BCC range 0.57–0.94); no tone pair equivalent
     at 10 pp; MDD 0.23–0.30.
   - R5: newer models shift the disparity to over-calling (Astra specificity 0.21–0.60).
   - R6: calibration by tone.
   - R7: melanoma — what can and cannot be said (45 of 55 melanomas in tones 1–2).
   - R8: run-to-run variation (our GPT-5.2 run vs the authors' run reach different conclusions).
4. **Proposed audit checklist** (from the protocol draft): a box or table of minimum reporting items.
5. **Discussion**
   - Why lighter tone groups did worse (hypotheses only: BCC phenotype, site, contributing clinic, label error).
   - Skin tone, not race.
   - Limitations: single runs; image-estimated tone; dermoscopy only, not phone photos; possible contamination
     (images are public on ISIC); Astra subset; 44 lesions without histopathology; no confounders beyond diagnosis.
6. **Data/code availability:** analysis code and per-lesion outputs.

## Figures and tables (all from existing outputs)
- Table 1: lesions by tone × diagnosis × verification (`phase1_metadata_facts.csv` + metadata).
- Fig 1: sensitivity and specificity by tone with 95% CI, per model (`phase2_per_tone.csv`).
- Fig 2: crude vs BCC-only vs standardised sensitivity by tone, GPT-5.2 (`phase2_by_diagnosis.csv`,
  `phase2_standardised.csv`).
- Fig 3: pairwise differences with Newcombe 90% CIs against ±10 pp and ±5 pp bands (`phase2_tost.csv`).
- Fig 4: MDD / required sample size versus sensitivity (`phase2_sample_size_generic.csv`).
- Supplementary: confusion matrices, calibration bins, melanoma table, pilot verification.
- Figures need matplotlib, which is not installed in `env/` (needs approval to install).

## Blockers before drafting text
1. Official model IDs, run dates and settings for GPT-5.2 / Luna / Astra (NOTES Q1). A journal will require them.
2. Confirm the `gpt52_luna_…derm_plus_clin` file is Luna (Q2). If unconfirmed, drop Luna close-up results.
3. Astra covers 200 non-balanced lesions: present it as secondary, or run the remaining 260 (costs money; needs
   your approval and a cost estimate).
4. Authorship and target journal.
