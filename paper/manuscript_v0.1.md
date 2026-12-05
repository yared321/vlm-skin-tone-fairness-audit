# Balanced and not significant is not fair: a reanalysis of skin-tone fairness in vision-language models for skin-lesion malignancy discrimination

[AUTHORS — Yared Solomon; Group 2, AI-4AI Computer Vision; affiliations TBD]

Draft v0.1, 2026-12-04. Author-facing notes are marked **[NOTE]**, **[CITE]** or **[VERIFY]** and must be resolved
before submission. Every number comes from `analysis/outputs/` and can be regenerated with
`python analysis/run_all.py`. Tables are in `paper/tables/`.

---

## Abstract

**Background.** Vision-language models (VLMs) are being evaluated for skin-lesion triage. Fairness across skin
tones is often judged by balancing the number of images per tone group and finding no statistically significant
difference between groups. A recent evaluation of GPT-5.2 on a tone-balanced subset of MILK10k concluded on this
basis that its performance was stable across skin tones.

**Methods.** We re-ran the published pipeline unchanged on the same 460 lesions (92 per image-estimated
skin-tone group; dermoscopy alone and with a clinical close-up). We also ran it on two newer models
[MODEL IDS]; one of them was run on the first 200 lesions only. We then analysed all outputs with:
- worst-group sensitivity;
- sensitivity within diagnosis, and diagnosis-standardised sensitivity;
- equivalence tests (two one-sided tests, margin 10 percentage points, 5 points secondary, Newcombe intervals);
- minimum detectable differences;
- specificity, positive-call rate and calibration by tone group.

All analyses were exploratory.

**Results.** We reproduced the published accuracy for dermoscopy alone (0.561 vs 0.559).
- **GPT-5.2.** Sensitivity varied from 0.29 to 0.81 across tone groups (dermoscopy). It was lowest in the three
  lighter groups. Within basal cell carcinoma alone it fell from 0.90 to 0.27. Diagnosis standardisation did not
  reduce the gap (0.58).
- **A newer model** had no significant accuracy difference across tones (p = 0.37). Yet its BCC sensitivity
  ranged from 0.57 to 0.94, and no tone-group pair could be shown equivalent.
- **The most sensitive model** detected malignancy uniformly (0.94–1.00) but its specificity varied from
  0.21 to 0.60 (p = 0.025). It called up to 90% of lesions in some groups malignant.
- **Across all models and conditions**, not one of 60 tone-group comparisons met equivalence at 10 points.
  With 38–48 malignant lesions per group, the smallest difference the design could reliably detect was 0.23–0.30.

**Conclusions.** Balancing tone groups and failing to find a significant difference does not show that a model
is fair. The original conclusion depended on summary metrics and on the power of the design. We propose a short
set of minimum reporting items for skin-tone audits: worst-group sensitivity, within-diagnosis comparison,
equivalence testing with a stated margin, power, specificity, calibration, and repeated runs.

---

## 1. Introduction

Large multimodal models can now take a photograph of a skin lesion and return a diagnosis. That has prompted
evaluations of their use in triage and referral [CITE: VLM dermatology evaluations]. Dermatology AI has a known
problem with skin tone. Darker skin is under-represented in public image datasets, and models trained or tested
on them can perform worse on darker skin [CITE: dataset skin-tone representation; DDI / performance-gap studies].
Audits of skin-tone fairness are therefore an expected part of any evaluation.

A common audit design has two steps. First, sample the same number of images from each skin-tone group. Second,
compare a summary metric across groups and conclude that performance is stable if the difference is not
statistically significant. Frederickson, Adunyah and Wang (2026) used this design to evaluate GPT-5.2
on a tone-balanced subset of MILK10k (460 lesions, 92 per tone group). They concluded that malignancy
discrimination was stable across skin tones [CITE: Frederickson KL, Adunyah SE, Wang Q. Front Med.
2026;13:1816102]. They made their code and lesion list public, and that openness is what made this study possible.

The design has three weaknesses that are well known in general but rarely addressed in dermatology AI audits.
1. **Absence of evidence is not evidence of absence.** A non-significant test cannot show that groups are equal.
   That requires an equivalence test with a pre-stated margin [CITE: Schuirmann TOST; equivalence testing
   tutorial].
2. **Balanced counts are not balanced difficulty.** Tone groups can contain very different diagnoses, so a
   difference (or its absence) between groups may reflect case mix rather than skin tone.
3. **Summary metrics hide where errors fall.** Accuracy, F1 and AUROC can stay stable while sensitivity and
   specificity move in opposite directions.

We reanalysed GPT-5.2 and two newer VLMs on the same lesions to ask one question: does the "fair across skin
tones" conclusion survive when these weaknesses are addressed? This study measures skin tone, not race or
ethnicity, which MILK10k does not record.

---

## 2. Methods

### 2.1 Data
We used the 460-lesion MILK10k subset defined by Frederickson et al. (lesion list from their repository). Each
lesion has one dermoscopic image and one clinical close-up (920 images), downloaded from the ISIC Archive
(CC-BY-NC). We obtained diagnoses from the MILK10k metadata and skin tone from the MILK10k supplementary file.

The tone label is MILK10k's `skin_tone_class`, an ordinal scale from 0 (darkest) to 5 (lightest) estimated from
the images. It is neither the Monk scale nor clinician-rated Fitzpatrick type. As in the original study, class 0
(n = 6) was merged into class 1, giving five groups of 92 lesions.

Table 1 shows the composition. Groups were balanced by count but not by diagnosis:
- 45 of the 55 melanomas are in groups 1–2;
- BCC rises from 20 lesions in group 1 to 37 in groups 4 and 5;
- 44 lesions (42 benign) were diagnosed by a single contributor's clinical assessment rather than histopathology,
  20 of them in group 1.

The full MILK10k training set contains only 16 melanomas at tone class 1 and none at class 0, and all 16 are in
the subset. A melanoma-specific comparison for the darkest tones is therefore not possible on MILK10k.

### 2.2 Models and inference
We used the authors' evaluation script unchanged, apart from file paths and a command-line model argument.

**Request.** Each lesion was sent once through the OpenAI Responses API with:
- a single user message containing the authors' zero-shot prompt (classify the lesion as Malignant or Benign
  and return JSON with `pred` and `confidence`);
- the dermoscopic image, plus the clinical close-up in the second condition (original files, base64-encoded);
- provider defaults for every other setting: no system prompt, no temperature or token limit set.

**Models.**
- GPT-5.2 (`gpt-5.2`).
- [MODEL ID — "GPT-5.6 Luna"].
- [MODEL ID — "GPT-6 Astra"]. Run on the first 200 lesions of the subset file, so its tone groups are unequal:
  41/42/38/37/42 lesions, 98 malignant.

All runs took place on [RUN DATES].

**[NOTE]** Confirm model IDs, run dates, and that the Luna close-up output file
(`gpt52_luna_…derm_plus_clin_predictions.csv`) was produced by Luna. If that cannot be confirmed, drop Luna's
close-up results.

**Outputs.** All lesions have a valid prediction (no invalid labels, no missing confidence values). The script retries a failed call up to three times and stops if it still fails. Retries were not logged, so we cannot say whether any occurred. The
probability of malignancy was P(malignant) = confidence if the prediction was Malignant, and
1 − confidence otherwise. This matches the original analysis.

### 2.3 Outcomes and statistics
- **Ground truth:** MILK10k `diagnosis_1` (malignant vs benign).
- **Outcomes by tone group:** sensitivity, specificity, positive-call rate (proportion called malignant),
  full confusion matrix, AUROC, and calibration. Calibration was measured with the expected calibration error
  (ECE): stated confidence against observed accuracy, five equal-width bins on [0.5, 1].
- **Primary fairness outcome:** worst-group sensitivity, because a missed cancer is the costliest error in triage.
- **Case mix:**
  - sensitivity within diagnosis (melanoma, BCC, SCC including in-situ SCC and keratoacanthoma);
  - diagnosis-standardised sensitivity, i.e. direct standardisation to the pooled malignant diagnosis mix;
  - BCC-only sensitivity as the main within-diagnosis comparison, because BCC is the only diagnosis with at
    least 17 lesions in every tone group.
- **Equivalence.** Each of the 10 tone-group pairs was classified at margin M = 10 percentage points (5 points
  reported alongside), using Newcombe hybrid-score intervals for the difference in sensitivity [CITE: Newcombe
  1998]:
  - *equivalent* if the 90% CI lay within ±M (two one-sided tests at α = 0.05);
  - *exceeds margin* if the 95% CI lay entirely beyond ±M;
  - *inconclusive* otherwise.
- **The original approach, for comparison:** χ² tests of accuracy and of sensitivity across the five groups.
- **Power:** the minimum detectable difference (MDD) for each pair at 80% power (two-sided α = 0.05), and the
  number of malignant lesions per group needed to show equivalence.
- **Intervals:**
  - single proportions within diagnosis: Clopper–Pearson;
  - other statistics: percentile bootstrap (B = 2,000, resampled within tone × diagnosis strata, seeded,
    paired across models).

Bootstrap intervals for minima, ranges and ECE are biased, so we report them as approximate. We did not use the
bootstrap for proportions at 0% or 100%. No multiplicity adjustment was applied. The study was not
pre-registered, so all analyses are exploratory. The margin was chosen before the manuscript was written and the
5-point results are shown for comparison.

---

## 3. Results

### 3.1 Reproduction
GPT-5.2 reproduced the published dermoscopy-only accuracy: 0.561 against 0.559 published. With the close-up,
accuracy was 0.648 against 0.609 published. The same model, prompt and images therefore gave results 4 points
apart in the second condition. Overall AUROC was 0.64 with dermoscopy alone and 0.72 with the close-up.

### 3.2 A sensitivity gap behind the summary metrics
For GPT-5.2 with dermoscopy alone (Table 2):
- **Sensitivity by tone group (1–5):** 0.79 (95% CI 0.66–0.89), 0.81 (0.69–0.92), 0.33 (0.21–0.46),
  0.35 (0.21–0.48) and 0.29 (0.17–0.42).
- **Specificity** did not differ significantly (0.55–0.77; χ² p = 0.17).
- **With the close-up:** sensitivity was 0.87, 0.79, 0.56, 0.48 and 0.52, while specificity stayed flat
  (p = 0.76).

The gap runs opposite to the usual concern: the model missed more cancers in the *lighter* groups.

In our run the χ² tests detect this gap (Table 3). The original paper also reported per-tone sensitivities
spanning 0.375 to 0.833 [VERIFY against paper] but judged stability on accuracy and F1. The gap was visible in
the original data. It was not the measure the conclusion rested on.

### 3.3 The gap is not explained by diagnosis mix
Tone groups 1–2 contain most melanomas, and groups 3–5 mostly keratinocyte cancers. Case mix is therefore an
obvious alternative explanation. The data do not support it.
- **Within BCC alone,** GPT-5.2 (dermoscopy) called malignant 18/20, 15/17, 10/30, 13/37 and 10/37 lesions
  (0.90 → 0.27; Table S1).
- **SCC in groups 3–5** was also frequently missed: 6/14, 3/10 and 2/6.
- **After standardising** each group to the pooled diagnosis mix, sensitivity was 0.85, 0.81, 0.27, 0.50 and 0.31.
  The gap was 0.58, against 0.52 unadjusted. The group-4 estimate depends on a single melanoma and should be
  read with caution.

So, among lesions with the same diagnosis, GPT-5.2 was far less likely to flag cancer in the lighter tone groups.
Six of the 10 tone-group pairs exceeded the 10-point margin (Table 3).

### 3.4 "Not significant" did not mean "equal"
The newer models show the problem the standard design creates.
- **GPT-5.6 Luna with the close-up:**
  - accuracy did not differ significantly across tones (χ² p = 0.37), and neither did sensitivity (p = 0.19);
  - yet sensitivity ranged from 0.69 to 0.85, and BCC-only sensitivity from 0.57 to 0.94;
  - one BCC tone-group pair exceeded the 10-point margin;
  - **none of its 10 pairs could be shown equivalent**, even at 10 points.
- **Dermoscopy alone:** Luna's accuracy difference was also non-significant (p = 0.19), while two BCC pairs
  exceeded the margin.

The reason is power. With 48 malignant lesions per group, the MDD between two groups at 80% power was 0.23–0.30
for these models (Table 3). Differences smaller than about 25 points would usually go undetected. Showing
equivalence within 10 points would need about 275 malignant lesions per group at a sensitivity of 0.80, or 155
at 0.90. Within 5 points it would need 1,097 and 617. The whole subset contains 230 malignant lesions.

Across all models and both imaging conditions:
- **0 of 60** tone-group comparisons met equivalence at ±10 points (or at ±5);
- **10** exceeded the 10-point margin (all for GPT-5.2);
- **the remaining 50** were inconclusive.

### 3.5 Higher sensitivity moved the disparity to false alarms
The model referred to as GPT-6 Astra (200 lesions) had the highest discrimination. Its AUROC was 0.79
(dermoscopy), against 0.63 for GPT-5.2 on the same lesions (paired difference 0.16, 95% CI 0.10–0.23).
- **Sensitivity** was near-uniform: 0.95, 0.94, 0.95, 0.94 and 1.00.
- **Specificity** was 0.33, 0.56, 0.24, 0.60 and 0.21 (χ² p = 0.025).
- **Proportion called malignant:** from 0.64 in group 2 to 0.90 in group 5.
- **Benign keratinocytic lesions** (seborrhoeic keratosis, lichen planus-like keratosis, solar lentigo) were
  almost always called malignant (1/10 correct in group 3, 0/4 in group 5).

By the standard approach this model would pass on sensitivity, accuracy and AUROC alike. Its errors were not
removed but moved: from missed cancers to unnecessary referrals, and unevenly across tone groups. Even so, its
sensitivity could not be shown equivalent across groups. This is because of the smaller sample (17–23 malignant
lesions per group; MDD 0.17–0.23), not because a difference was found.

### 3.6 Calibration
All models were overconfident, i.e. stated confidence exceeded observed accuracy. Overall ECE was:
- GPT-5.2: 0.12 (dermoscopy), 0.08 (with close-up);
- Luna: 0.13 and 0.08;
- Astra: 0.18 and 0.15.

For GPT-5.2 with dermoscopy, ECE was 0.05 and 0.01 in groups 1–2 but 0.23 and 0.20 in groups 4–5. In other
words, the model was most overconfident where it missed the most cancers.

### 3.7 Melanoma
Only 10 melanomas fall in groups 3–5 (4, 1 and 5).
- GPT-5.2 with dermoscopy flagged 33/45 melanomas in groups 1–2 (0.73; 95% CI 0.58–0.85) and 3/10 in groups 3–5
  (0.30; 0.07–0.65).
- With the close-up: 36/45 (0.80) and 2/10 (0.20).

The 3–5 estimates are too imprecise for any conclusion. Because the models were asked only for a binary
malignancy call, these are detection rates, not melanoma-specific diagnoses. MILK10k cannot support a
melanoma-specific fairness comparison across skin tones.

---

## 4. Discussion

The conclusion that GPT-5.2's malignancy discrimination is stable across skin tones does not survive reanalysis.
More importantly, the reason is general.
- A balanced design with 92 lesions per group cannot detect sensitivity gaps of about 25 points.
- A non-significant test cannot show equivalence.
- Accuracy can stay flat while sensitivity and specificity move in opposite directions.

Each of the three models illustrates a different way this design can mislead:
- **GPT-5.2:** a large within-diagnosis sensitivity gap that summary metrics did not foreground;
- **Luna:** non-significant differences that were nonetheless not shown to be equal;
- **Astra:** uniform sensitivity achieved by over-calling, with uneven specificity.

**Why lighter tone groups fared worse for GPT-5.2.** We cannot say. Diagnosis does not explain it, but the
following could, and none is recorded in a form we could analyse:
- BCC subtype (pigmented BCC may be more common and more conspicuous in darker skin [CITE]);
- anatomical site, missing for 173 of 460 lesions;
- the contributing clinic or camera;
- errors in the image-estimated tone label.

This matters for interpretation. "Skin tone" in an image-derived label can stand in for lesion appearance or
acquisition context. A fairness audit should report such disparities but should not attribute them to skin tone
itself without further evidence.

**Run-to-run variability.** Our re-run of an unchanged pipeline differed from the published one by 4 points in
accuracy with the close-up, and per-tone sensitivity ranges also differed. A single run per lesion is therefore
not a stable basis for a fairness claim. Repeated runs, with per-lesion agreement reported, should be standard
for evaluations of stochastic models.

**Proposed minimum reporting items for skin-tone audits of diagnostic AI** (Box 1):
1. Report sensitivity and specificity per tone group with CIs and full confusion matrices, not only
   accuracy, F1 or AUROC.
2. Use worst-group sensitivity as the headline fairness metric.
3. Report the diagnosis mix per tone group, plus within-diagnosis or diagnosis-standardised sensitivity.
4. State an equivalence margin in advance and test equivalence. Never infer equality from non-significance.
5. Report the minimum detectable difference, or the sample size needed for the chosen margin.
6. Report the positive-call rate and calibration by tone group, so that over-calling is visible.
7. Use repeated runs and report per-lesion agreement for stochastic models.
8. Report how tone was labelled (image-estimated vs clinician-rated) and avoid claims about race.

**Limitations.**
- One run per lesion and per model. The newer models are identified by internal names pending confirmation
  [NOTE].
- Astra was evaluated on 200 non-balanced lesions only.
- Tone was estimated from images, not clinician-rated.
- Images were specialist dermoscopy and close-ups, not the phone photographs that under-served patients would
  more likely take.
- MILK10k images are publicly available, so training-data contamination cannot be excluded.
- 44 lesions lacked histopathology.
- The analyses were exploratory and not pre-registered, and no multiplicity adjustment was made.
- The equivalence sample sizes assume independent groups and no true difference.

These limitations bear mainly on the size and cause of the disparities. They do not bear on the central
methodological point, which follows from the design.

**Conclusion.** A balanced sample and a non-significant test are not evidence that a model is fair. In this case
they hid a large sensitivity gap in one model, an inconclusive comparison in another, and a shift to uneven
over-calling in a third. Skin-tone audits of diagnostic AI should report worst-group sensitivity, control for
diagnosis, test equivalence against a stated margin, and report their power.

---

## Data and code availability
Analysis code, per-lesion model outputs and all tables:
[REPOSITORY URL]. One command (`python analysis/run_all.py`) regenerates every table from the raw outputs. The
original inference pipeline and lesion list are from github.com/qwangmsk/Melanoma-Detect. MILK10k images are
available from the ISIC Archive under CC-BY-NC.

## Acknowledgements
We thank Frederickson, Adunyah and Wang for releasing their code and lesion list. [OTHER]

## Figures (to be generated; matplotlib not yet installed)
- **Figure 1.** Sensitivity and specificity by tone group with 95% CIs, three models × two imaging conditions.
- **Figure 2.** GPT-5.2: crude, BCC-only and diagnosis-standardised sensitivity by tone group.
- **Figure 3.** All tone-group pairwise differences in sensitivity with Newcombe 90% CIs against ±10 and ±5
  point equivalence bands.
- **Figure 4.** Minimum detectable difference and required sample size against sensitivity, with this study's
  per-group sample size marked.

## Tables
- Table 1 — `paper/tables/table1_cohort.md`
- Table 2 — `paper/tables/table2_per_tone.md`
- Table 3 — `paper/tables/table3_fairness_tests.md`
- Table S1 — `paper/tables/tableS1_by_diagnosis.md`
