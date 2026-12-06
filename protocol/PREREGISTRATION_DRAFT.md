# Pre-registration (DRAFT, not registered)

**Auditing skin-tone fairness of vision-language models for skin-lesion malignancy discrimination:
equivalence testing, diagnosis-mix control and run-to-run stability**

Status: draft v0.2, 2026-12-04 (margin fixed at 10 pp), Yared Solomon (AI-4AI Computer Vision Group). Not yet registered. Items marked
**[DECIDE]** need a decision from the PI before registration. Items marked **[VERIFY]** are facts about
external datasets taken from memory, not from this repo; they must be checked before registration.
Format follows the OSF Preregistration template.

Credit: the inference pipeline and the MILK10k 460-lesion subset come from Frederickson, Adunyah & Wang (2026),
*Front. Med.* 13:1816102 (github.com/qwangmsk/Melanoma-Detect). The pilot runs, reanalysis and this protocol are
Yared Solomon's work.

---

## 1. Study information

### 1.1 Description
A published audit (Frederickson et al., 2026) concluded that GPT-5.2's malignancy discrimination is "stable
across skin tones". The basis was tone-balanced counts on MILK10k (92 lesions per group) and between-group
differences that were not statistically significant. Our exploratory reanalysis of existing outputs (Section 1.4)
suggests this design cannot support that conclusion. It has too little power to detect clinically relevant gaps.
It tests no equivalence. It does not control for diagnosis mix. Its accuracy-based summaries can hide large
sensitivity gaps.

This study does two things:
- It pre-specifies an audit protocol that any future model can be run through.
- It applies the protocol to several vision-language models (VLMs) across datasets that differ in how skin tone
  is labelled and how images are captured.

The task is **malignancy discrimination** (malignant vs benign), with melanoma as a sub-analysis. The study
measures **skin tone** (image-estimated or clinician-rated Fitzpatrick type). It makes **no claims about race or
ethnicity**, because none of the datasets record them.

### 1.2 Research questions
- **RQ1 (method).** How often does the standard audit ("tone-balanced counts + no significant difference")
  declare "no difference" when a pre-specified equivalence test cannot establish equivalence?
- **RQ2 (disparity).** Does VLM sensitivity for malignant lesions differ across skin-tone groups by more than a
  pre-specified margin *M*, overall and within diagnosis?
- **RQ3 (case mix).** Do tone-group differences persist after controlling for diagnosis (within-diagnosis and
  diagnosis-standardised sensitivity)?
- **RQ4 (stability).** Are tone-group conclusions stable across repeated runs of the same model on the same images?
- **RQ5 (exploratory).** Do the results change with clinician-rated Fitzpatrick type, phone photos instead of
  dermoscopy, or signs of training-data contamination?

### 1.3 Hypotheses
For each model × dataset, every tone-group pair is placed in **one of three classes** using sensitivity
differences. This is the confirmatory decision rule. Let *d* be the difference in sensitivity between two groups.
- **Equivalent:** the 90% Newcombe CI of *d* lies entirely within (−*M*, +*M*). This is two one-sided tests at α = 0.05.
- **Different by more than the margin:** the 95% Newcombe CI of *d* lies entirely outside [−*M*, +*M*],
  with Holm adjustment across pairs.
- **Inconclusive:** neither of the above.

The hypotheses:
- **H1 (RQ1).** In at least one model × dataset cell, the paper-style test of accuracy across tone groups
  (chi-square, α = 0.05) is non-significant while sensitivity equivalence across all tone groups is *not*
  established. This is a directional prediction. We also report, as a descriptive outcome, the proportion of
  cells in which this happens.
- **H2 (RQ2).** For at least one model, at least one pair of tone groups is "different by more than the margin"
  in sensitivity on MILK10k.
- **H3 (RQ3).** For GPT-5.2 on MILK10k, the gap in BCC-only sensitivity between tone groups 1–2 pooled and
  3–5 pooled exceeds *M* (95% CI lower bound > *M*) in fresh runs. This replicates the exploratory finding in 1.4
  on new runs, so it is confirmatory only on data generated after registration.
- **H4 (RQ4).** No directional prediction. We estimate how much tone-group sensitivity varies between runs and
  how often each pair's three-way class changes between runs.

### 1.4 What is already known (data seen before registration)
This must be stated for an honest pre-registration. Before registration, the author had already:
- reproduced the authors' pipeline;
- run GPT-5.2 (460 lesions), "GPT-5.6 Luna" (460) and "GPT-6 Astra" (first 200 lesions) on MILK10k;
- carried out an exploratory reanalysis (`analysis/PHASE2_SUMMARY.md`).

Key exploratory results:
- GPT-5.2 dermoscopy-only sensitivity by tone group was 0.79 / 0.81 / 0.33 / 0.35 / 0.29.
- BCC-only sensitivity was 0.90 / 0.88 / 0.33 / 0.35 / 0.27.
- No pair of tone groups was equivalent at 5 or 10 pp for any model.

H2 and H3 were formed after seeing these data. They are confirmatory **only** on runs made after registration.
The existing outputs are reported as exploratory/pilot results and are kept separate.

---

## 2. Design plan

- **Study type:** observational evaluation of AI models on retrospective, de-identified public image datasets.
  No human participants are recruited.
- **Blinding:** not applicable to model inference. Analysts are not blinded to tone group, but the analysis code
  (`analysis/run_all.py`) is frozen and its hash recorded at registration. Any later change is logged as a deviation.
- **Unit of analysis:** the lesion. For MILK10k, each lesion has one dermoscopic image and one clinical
  close-up. For datasets with one image per lesion, the lesion and the image are the same.
- **Factors:**
  - model;
  - dataset;
  - imaging condition (dermoscopy only / dermoscopy + close-up / clinical or phone photo only, where available);
  - skin-tone group;
  - run index (repeated-runs subset only).

---

## 3. Sampling plan

### 3.1 Datasets

| Dataset | Tone label | Images | Use | Access / licence |
|---|---|---|---|---|
| MILK10k 460-lesion subset (Frederickson et al.) | `skin_tone_class` 0–5, estimated from the image; 0 merged into 1 → 5 groups | dermoscopy + clinical close-up | primary; comparable with the published audit | public on ISIC, CC-BY-NC (in repo) |
| DDI (Stanford Diverse Dermatology Images) **[VERIFY]** | Fitzpatrick skin type, reported as groups I–II / III–IV / V–VI **[VERIFY]** | clinical photos, biopsy-confirmed **[VERIFY]** | clinician-rated tone; RQ5 | data-use agreement via Stanford AIMI **[VERIFY]**; licence must allow sending images to third-party APIs **[VERIFY]** |
| PAD-UFES-20 **[VERIFY]** | Fitzpatrick type, recorded for part of the cases **[VERIFY]** | smartphone photos | phone-photo condition; RQ5 | licence and API use **[VERIFY]** |

**Licence gate.** Before any image from a dataset is sent to a commercial API, we must confirm that its licence
and data-use agreement allow it. Any dataset that fails this check is dropped and the drop is reported.

**Label harmonisation, fixed before any run:**
- **Malignant:** melanoma (invasive and in situ), BCC, SCC (invasive and in situ), keratoacanthoma, and MILK10k
  collision lesions with at least one malignant component.
- **Actinic keratosis (PAD-UFES-20):** **[DECIDE]** whether to treat it as benign or exclude it. We propose to
  exclude it from the primary analysis and add it as benign in a sensitivity analysis.
- **Lesions without histopathology:** kept in the primary analysis. They are excluded in a sensitivity analysis
  (MILK10k has 44 such lesions: 42 benign, 2 malignant).

### 3.2 Models
- **[DECIDE]** the final list. It must include at least two proprietary providers and at least one open-weight
  model.
- For continuity, include GPT-5.2 and the models referred to internally as "GPT-5.6 Luna" and "GPT-6 Astra",
  once their official IDs are confirmed (NOTES.md Q1).
- For every run, record:
  - provider and exact model ID or snapshot;
  - API version and date(s) of the calls;
  - all request parameters (temperature, top-p, reasoning effort, max output tokens, system prompt — "none"
    if none);
  - image encoding;
  - raw response text;
  - token usage and cost;
  - for open-weight models, the weights hash and the inference software version.

### 3.3 Inference procedure (fixed)
- **Prompt:** the authors' original malignancy prompt, verbatim, for comparability. The dermoscopy-only and
  dermoscopy + close-up variants are in README.md. For datasets with clinical photos only, the word "dermoscopic"
  is replaced by "clinical" and nothing else changes. **[DECIDE]** whether to add one secondary prompt that asks
  directly for P(malignant).
- **Settings:** provider defaults, recorded exactly. Temperature is not fixed because some reasoning models do
  not accept it. **[DECIDE]** whether to fix temperature for models that do accept it.
- **Images:** original files, base64 JPEG/PNG, no resizing. For MILK10k the order is the dermoscopic image, then
  the close-up.
- **Parsing:**
  1. Strip code fences and take the first JSON object.
  2. Normalise `pred` case-insensitively to Malignant or Benign. `confidence` must lie in [0, 1].
  3. On any failure, retry up to 3 times.
  4. If it still fails, record the lesion as **missing**. The raw text is always saved.

### 3.4 Repeated runs
- Choose a fixed subset of MILK10k lesions, seeded and stratified by tone × diagnosis group. **[DECIDE]**
  the size; we propose 200 lesions.
- Run every model **5 times** on it, with identical settings and calls spread over at least 2 different days.
- For "GPT-6 Astra", **[DECIDE]** whether to complete the remaining 260 lesions so that it has all 460.

### 3.5 Sample size
- **Fixed by the datasets.** Every eligible lesion is run once. There is no stopping rule.
- **Power is limited, and we say so in advance.** For two groups with true sensitivity *p* and no true
  difference, showing equivalence at margin *M* with 80% power (α = 0.05 per one-sided test) needs this many
  malignant lesions per group (`analysis/outputs/phase2_sample_size_generic.csv`):

| sensitivity | M = 5 pp | M = 10 pp |
|---|---|---|
| 0.70 | 1,439 | 360 |
| 0.80 | 1,097 | 275 |
| 0.90 | 617 | 155 |
| 0.95 | 326 | 82 |

- **What this means for MILK10k.** It has 38–48 malignant lesions per group. At 48 per group the minimum
  detectable difference (80% power, two-sided α = 0.05) is 0.13–0.29, and the 95% CI half-width for one group's
  sensitivity is about 0.06–0.14.
- **Expected outcome.** Equivalence at 5 pp cannot be reached on any dataset listed. Equivalence at 10 pp is
  reachable only for models with very high sensitivity, and only if a dataset has 80–160 or more malignant
  lesions per group. DDI's malignant count per Fitzpatrick group must be checked **[VERIFY]**.
- **Consequence for reporting.** Where a test is underpowered we still run it and report the result as
  "inconclusive", never as "equivalent". Worst-group sensitivity with its CI is the primary estimate in every case.

---

## 4. Variables

**Outcome per lesion** (per model, condition and run):
- predicted label (Malignant / Benign / missing);
- stated confidence;
- P(malignant) = conf if Malignant, else 1 − conf.

**Primary outcomes:**
1. **Worst-group sensitivity:** the minimum across tone groups, with a 95% CI (percentile bootstrap, B = 2,000,
   stratified by tone × diagnosis; flagged as approximate because it is a minimum).
2. **The three-way class of every tone-group pair** for sensitivity at margin *M* (Section 1.3), and whether all
   pairs are equivalent. Requiring every pair to pass is an intersection-union test, which is valid at α = 0.05
   without adjustment.

**Secondary outcomes** (all per tone group):
- specificity;
- positive-prediction rate;
- full confusion matrix;
- AUROC;
- within-diagnosis sensitivity (BCC, SCC, melanoma);
- diagnosis-standardised sensitivity and specificity;
- calibration: ECE (5 equal-width bins on [0.5, 1]), mean overconfidence, Brier score, reliability diagram;
- missingness rate.

**Stability outcomes** (repeated runs):
- per-lesion flip rate;
- Fleiss' κ across the 5 runs;
- range of per-tone sensitivity across runs;
- number of tone pairs whose three-way class changes between runs.

**Margin M = 10 percentage points** (absolute difference in sensitivity), primary. Decided by the PI on
2026-12-04. All equivalence results are also reported at **5 pp as a secondary margin**.

Rationale: 10 pp is the largest gap we would still call practically equal for malignancy screening. It is also
the smallest margin any available dataset can test in principle (Section 3.5). 5 pp would need roughly
600–1,700 malignant lesions per tone group, which no listed dataset has. Choosing 10 pp does not soften the
disparity finding: the class "different by more than the margin" also uses M = 10 pp, so only gaps larger than
10 pp count as disparities.

---

## 5. Analysis plan

Everything is implemented in `analysis/` and regenerated by `python analysis/run_all.py`. All randomness is
seeded.

1. **Descriptives.** Lesions by tone × diagnosis × verification type, for each dataset.
2. **Per-group metrics.**
   - Proportions get Clopper–Pearson 95% CIs.
   - Differences in proportions get Newcombe hybrid-score CIs: 90% for TOST, 95% for the "different by more
     than the margin" class.
   - Non-proportion statistics (AUROC, ECE, Brier, worst-group, gap) get bootstrap CIs. Bootstrap CIs are not
     used for proportions at 0% or 100%.
3. **Equivalence and disparity.** The three-way classification of all pairs:
   - 10 pairs for MILK10k (5 groups);
   - 3 pairs for DDI and PAD-UFES-20 (Fitzpatrick I–II / III–IV / V–VI) **[VERIFY]** that the counts support
     three groups; if not, use 2 pre-specified groups, I–III vs IV–VI.
   - Holm adjustment applies to the "different by more than the margin" class within each model × dataset ×
     condition.
4. **Case mix.**
   - Within-diagnosis sensitivity for any diagnosis with ≥ 10 lesions in every tone group being compared.
   - Direct standardisation to the dataset's pooled malignant diagnosis mix, only if every tone × diagnosis cell
     has ≥ 5 lesions. Otherwise standardisation is not done and we say so. (In the exploratory reanalysis, cells
     with n = 1 gave intervals that were too narrow.)
5. **The standard audit, for contrast (RQ1).** A chi-square test of accuracy, and one of sensitivity, across
   tone groups at α = 0.05, reported next to the equivalence result for every cell.
6. **Melanoma sub-analysis.**
   - Detection rate (melanoma called malignant), reported only for groups with ≥ 10 melanomas; otherwise only
     the counts are shown.
   - MILK10k has no melanomas in its darkest raw class and only 16 at tone 1. A comparison of melanoma across
     tones is declared not feasible on MILK10k.
7. **Missing data.**
   - Primary analysis: complete cases, with missingness reported by tone group.
   - Sensitivity analyses: missing treated as wrong (worst case) and as Benign.
   - If missingness differs across tone groups by more than 5 pp, this is reported as a fairness finding in
     its own right.
8. **Sensitivity analyses.**
   - Exclude lesions without histopathology.
   - Handle actinic keratosis the other way (benign instead of excluded).
   - For MILK10k only: keep raw tone class 0 separate (n = 6, descriptive only).
9. **Model comparisons (exploratory).** Paired differences in worst-group sensitivity and AUROC on shared
   lesions, with bootstrap CIs.
10. **Contamination probe (exploratory; RQ5)** **[DECIDE]** the design. Options:
    - (a) ask the model to name the ISIC ID or diagnosis of a MILK10k image and compare with chance;
    - (b) compare performance on original vs mildly transformed images (flip, crop, colour jitter);
    - (c) compare MILK10k with non-ISIC datasets at matched diagnosis mix.

    Only descriptive conclusions will be drawn.

**Inference criteria:** α = 0.05. One-sided α = 0.05 for each TOST component, which is equivalent to a 90% CI.
No conclusions are drawn from p-values alone. Every claim is accompanied by its estimate and interval.

**Exclusions:** only lesions with unusable images (corrupt or missing file), listed by ID. No outlier exclusion.

---

## 6. Other

- **Deviations:** any change after registration is logged in NOTES.md with its date and reason, and reported
  in the paper.
- **Data and code:** analysis code and per-lesion outputs (including raw model text) will be released, subject
  to dataset licences. Images are not redistributed.
- **Ethics:** public, de-identified datasets only. **[VERIFY]** whether the institution requires an exemption
  determination.
- **Budget:** a per-run cost and time estimate will be produced once the model list is fixed. It needs current
  pricing for the chosen models, which is not in the repo. No API runs happen before the PI approves it.

### Decisions needed before registration
1. ~~Margin *M*~~ — decided: 10 pp primary, 5 pp secondary (2026-12-04).
2. Model list, and official IDs for "Luna" and "Astra".
3. Datasets after the licence and API-use checks (DDI, PAD-UFES-20).
4. Actinic-keratosis handling.
5. Size of the repeated-runs subset; whether to complete Astra on all 460 lesions.
6. Whether to fix temperature; whether to add a secondary P(malignant) prompt.
7. Contamination-probe design.
