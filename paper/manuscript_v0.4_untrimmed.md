# Balanced and not significant is not fair: a reanalysis of skin-tone fairness in vision-language models for skin-lesion malignancy discrimination

Yared Solomon, Research Fellow [NOTE: affiliation and contact details on hold]

Draft v0.3, 2026-12-04 (earlier drafts kept as `paper/manuscript_v0.1.md` and `paper/manuscript_v0.2.md`). v0.2
made the logged December 2026 re-runs the primary analysis and added repeated runs, the reasoning-effort experiment
and GPT-6 Astra on all 460 lesions. v0.3 adds the revised-prompt experiment (Section 3.9, Table 5, Table S4).
Author-facing notes are marked **[NOTE]**, **[CITE]** or **[VERIFY]** and must be resolved before submission.
Every number comes from `analysis/outputs/` and can be regenerated with `python analysis/run_all.py`. Tables are
in `paper/tables/`.

---

## Abstract

**Background.** Vision-language models (VLMs) are being evaluated for skin-lesion triage. Fairness across skin
tones is often judged by balancing the number of images per tone group and finding no statistically significant
difference between groups. A recent evaluation of GPT-5.2 on a tone-balanced subset of MILK10k used this
approach and concluded that its performance was stable across skin tones.

**Methods.** We re-ran the published zero-shot pipeline on the same 460 lesions (92 per image-estimated
skin-tone group), with dermoscopy alone and with a clinical close-up added. We logged every request and response.
- GPT-5.2 and GPT-5.6 Luna were run three times each at the provider's default settings.
- GPT-5.2 was also run once with its reasoning-effort setting raised from the default ("none") to "medium".
- GPT-6 Astra was run once.
- GPT-5.2 (both effort settings) and Luna were run once more with a revised prompt that defined malignancy and
  asked for a diagnosis and a probability.

We analysed the outputs with:
- worst-group sensitivity;
- sensitivity within diagnosis, and diagnosis-standardised sensitivity;
- equivalence classification of tone-group pairs (margin 10 percentage points; 5 points secondary);
- minimum detectable differences;
- specificity, positive-call rate and calibration by tone group;
- agreement across repeated runs.

All analyses were exploratory.

**Results.** Overall accuracy of GPT-5.2 with dermoscopy alone reproduced in all three runs (0.557–0.563;
published 0.559).
- **GPT-5.2 at default settings.** In every run, sensitivity was 0.79–0.82 in tone groups 1–2 and 0.25–0.38 in
  groups 3–5. Within basal cell carcinoma (BCC) alone, sensitivity fell from 0.90–0.95 in group 1 to 0.22–0.30 in the
  worst group. The gap remained
  after standardising for diagnosis (0.59). Six of ten tone-group pairs exceeded the 10-point margin.
- **The default reasoning setting drove much of this.** At medium effort, worst-group sensitivity rose by 0.35
  (95% CI 0.25 to 0.50) and the gap narrowed by 0.23 (0.10 to 0.40), while specificity fell by 0.21. AUROC
  changed little (+0.04). A BCC deficit in groups 3–4 remained.
- **"Not significant" did not mean "equal".** In three model–condition combinations the χ² test of sensitivity
  across tones was non-significant (p = 0.35–0.61). Even so, 27 of their 30 tone-group pairs could not be shown
  equivalent. A re-implementation of the original study's F1 test passed GPT-5.2 at medium effort, Luna and
  Astra. Yet with dermoscopy, the same test on sensitivity found significant differences in 6 of 10 pairs for Luna.
  Applied to the published results, the re-implemented test found 4 of 10 significant F1 differences with
  dermoscopy, where the original study reported none.
- **The most sensitive model, GPT-6 Astra,** detected malignancy uniformly (0.90–0.96 with dermoscopy) but
  called 67–87% of lesions malignant, with specificity from 0.23 to 0.57 across groups.
- **Overall,** only 3 of 80 primary tone-group comparisons met equivalence at ±10 points, all for Astra. With
  38–48 malignant lesions per group, the design could reliably detect only differences of about 0.14–0.30.
- **Repeat runs.** Repeated runs gave the same label for 73–84% of lesions. For GPT-5.2 with the close-up, the
  equivalence classification of 4 of the 10 pairs changed between runs.
- **A clearer prompt did not remove the gap.** With the revised prompt, every model–condition combination called
  fewer lesions malignant except GPT-5.2 at default effort with dermoscopy, whose gap narrowed from 0.50 to 0.33.
  With the close-up, GPT-5.2 at medium effort fell from 0.75 to 0.31 in worst-group sensitivity (−0.44, 95% CI
  −0.58 to −0.31). AUROC changed by −0.04 to +0.01. No tone pair could be shown equivalent. Missed basal cell
  carcinomas in groups 3–5 were often named actinic keratosis, which the prompt defined as benign.

**Conclusions.** Balancing tone groups and failing to find a significant difference does not show that a model
is fair. Here the fairness verdict also depended on an inference setting that was not reported, and on the
wording of the prompt. We propose
minimum reporting items for skin-tone audits: worst-group sensitivity, within-diagnosis comparison, equivalence
testing with a stated margin, power, specificity and calibration, repeated runs, and complete inference settings.

---

## 1. Introduction

Large multimodal models can now take a photograph of a skin lesion and return a diagnosis. That has prompted
evaluations of their use in triage and referral [1–3]. Dermatology AI has a known
problem with skin tone. Darker skin is under-represented in public image datasets, and models trained or tested
on them can perform worse on darker skin [4–6].
Audits of skin-tone fairness are therefore an expected part of any evaluation.

A common audit design has two steps. First, sample the same number of images from each skin-tone group. Second,
compare a summary metric across groups and conclude that performance is stable if the difference is not
statistically significant. Frederickson, Adunyah and Wang (2026) used this design to evaluate GPT-5.2 on a
tone-balanced subset of MILK10k (460 lesions, 92 per tone group). They concluded that malignancy discrimination
was stable across skin tones [7]. They made
their code and lesion list public, and that openness is what made this study possible.

The design has weaknesses that are well known in general but rarely addressed in dermatology AI audits.
1. **Absence of evidence is not evidence of absence.** A non-significant test cannot show that groups are equal.
   That requires an equivalence test with a pre-stated margin [8, 9].
2. **Balanced counts are not balanced difficulty.** Tone groups can contain very different diagnoses, so a
   difference (or its absence) between groups may reflect case mix rather than skin tone.
3. **Summary metrics hide where errors fall.** Accuracy, F1 and AUROC can stay stable while sensitivity and
   specificity move in opposite directions.
4. **A single run of a stochastic model, at settings that are not reported, is not a fixed object.** Hosted VLMs
   give different answers to the same input. Their behaviour also depends on provider defaults, such as how much
   "reasoning" the model does before answering. Audits rarely record these defaults.

We re-ran GPT-5.2 and two newer VLMs on the same lesions, with full logging and repeated runs, to ask one
question: does the "fair across skin tones" conclusion survive when these weaknesses are addressed? This study
measures skin tone, not race or ethnicity, which MILK10k does not record.

---

## 2. Methods

### 2.1 Data
We used the 460-lesion MILK10k subset defined by Frederickson et al. (lesion list from their repository). Each
lesion has one dermoscopic image and one clinical close-up (920 images), downloaded from the ISIC Archive
(CC-BY-NC) [11]. We took diagnoses from the MILK10k metadata and skin tone from the MILK10k supplementary file.

The tone label is MILK10k's `skin_tone_class`, an ordinal scale from 0 (darkest) to 5 (lightest) estimated from
the images. It is neither the Monk scale nor clinician-rated Fitzpatrick type. As in the original study, class 0
(n = 6) was merged into class 1, giving five groups of 92 lesions.

Table 1 shows the composition. Groups were balanced by count but not by diagnosis:
- 45 of the 55 melanomas are in groups 1–2;
- BCC rises from 20 lesions in group 1 to 37 in groups 4 and 5;
- 44 lesions (42 benign) were diagnosed by a single contributor's clinical assessment rather than histopathology,
  20 of them in group 1. The original study describes the diagnoses as histopathology-confirmed.

The original authors excluded lesions labelled indeterminate epidermal proliferations before sampling. In
MILK10k, every such lesion is a solar or actinic keratosis, so the subset contains none.

The full MILK10k training set contains only 16 melanomas at tone class 1 and none at class 0, and all 16 are in
the subset. A melanoma-specific comparison for the darkest tones is therefore not possible on MILK10k.

### 2.2 Models and inference
**Prompt and request.** We used the authors' zero-shot prompt, unchanged. Our runner checks it character for
character against the authors' script before any call. The model is asked to classify the lesion as Malignant or
Benign and to return JSON with `pred` and `confidence`.

Each request was a single user message sent through the OpenAI Responses API. It contained the prompt and the
dermoscopic image, plus the clinical close-up in the second condition (original JPEG files, base64-encoded). As
in the original study, no system prompt, temperature or token limit was set.

**Logging.** For every call we logged:
- the request settings;
- the model identifier and settings returned by the API, including reasoning effort and temperature;
- the raw response text and token usage;
- every retry.

All 6,960 calls in the original-prompt re-runs returned a valid label and confidence. One call failed with a
transient server error and succeeded on retry. All 2,760 revised-prompt calls returned valid output at the first
attempt.

**Models and runs** (Table 4 lists them; all re-runs took place on 4 December 2026):
- **GPT-5.2** (`gpt-5.2`; the API returned snapshot `gpt-5.2-2025-12-11`). Its default reasoning effort is
  "none", as confirmed by the API in every response. We ran it three times at the default setting, and once
  with reasoning effort set to "medium".
- **GPT-5.6 Luna** (`gpt-5.6-luna`), which the provider describes as a cost-optimised model. Default effort is
  "medium". Run three times.
- **GPT-6 Astra** (`gpt-6-astra`). Default effort is "medium". Run once because of cost. The first 200 lesions
  come from the earlier run described below and the remaining 260 from the re-run, so its two halves were
  obtained on different dates.

The API reported temperature 1.0 for all runs. Luna and Astra are identified only by alias, because the API
returned no dated snapshot for them.

**Revised prompt.** After the original-prompt re-runs had been analysed, we tested whether a clearer prompt would
change the result. The revised prompt:
- told the model which images it was given (one dermoscopic image, or a dermoscopic image and a clinical
  close-up, with a text label before each image);
- defined malignant as melanoma (including in situ), basal cell carcinoma, or squamous cell carcinoma (including
  in situ / Bowen's disease and keratoacanthoma), and everything else, including actinic keratosis, as benign;
- asked for the single most likely diagnosis, the label, and the probability that the lesion is malignant.

Output was constrained to a strict JSON schema. The 460 lesions include no actinic keratoses (Section 2.1), so any
lesion the model named actinic keratosis was misdiagnosed. The full text is in the code repository (`analysis/run_models.py`). GPT-5.2 at default and at medium
effort and Luna (default effort) were each run once with both imaging conditions (2,760 calls). Astra was not run,
because of cost. For the revised prompt, P(malignant) was the stated probability. The label and the probability
disagreed (probability on the other side of 0.5) for 3 of the 2,760 calls, all Luna. We kept the model's label.

**Earlier run.** About three months before the re-runs (around September 2026; the exact date was not
recorded), AI-4AI Computer Vision Group 2 ran the authors' script once per lesion (Astra on the first 200 lesions
only) without logging settings or retries. We use that run to check reproducibility (Section 3.1) and report it in
full as Supplementary Tables S2–S3. Because settings were not logged, model identity rests on the group's run
records. For Luna, the label agreement of that run with the Luna re-runs (0.82) equals the agreement between Luna
re-runs (0.82), which is consistent with those records.

**Primary estimates.** For GPT-5.2 at default settings and for Luna, the first of the three runs is reported as
the primary estimate. It was chosen because it was first, not on its results. Ranges over the three runs are
given in Table 4. The probability of malignancy was P(malignant) = confidence if the prediction was Malignant,
and 1 − confidence otherwise, as in the original analysis.

### 2.3 Outcomes and statistics
- **Ground truth:** MILK10k `diagnosis_1` (malignant vs benign).
- **Outcomes by tone group:** sensitivity, specificity, positive-call rate (proportion called malignant), full
  confusion matrix, AUROC, and calibration. Calibration was measured with the expected calibration error (ECE):
  stated confidence against observed accuracy, five equal-width bins on [0.5, 1].
- **Primary fairness outcome:** worst-group sensitivity, because a missed cancer is the costliest error in triage.
- **Case mix:**
  - sensitivity within diagnosis (melanoma, BCC, and SCC including in-situ SCC and keratoacanthoma);
  - diagnosis-standardised sensitivity, i.e. direct standardisation to the pooled malignant diagnosis mix;
  - BCC-only sensitivity as the main within-diagnosis comparison, because BCC is the only diagnosis with at
    least 17 lesions in every tone group.
- **Equivalence.** Each of the 10 tone-group pairs was classified at margin M = 10 percentage points (5 points
  reported alongside), using Newcombe hybrid-score intervals for the difference in sensitivity
  [10]:
  - *equivalent* if the 90% CI lay within ±M (two one-sided tests at α = 0.05);
  - *exceeds margin* if the 95% CI lay entirely beyond ±M;
  - *inconclusive* otherwise.
- **A conventional significance test, for comparison:** χ² tests of accuracy, sensitivity and specificity across
  the five groups.
- **The original study's test, re-implemented:** pairwise bootstrap comparisons of F1 score between tone groups,
  with Benjamini–Hochberg (BH) adjustment. The original code for this test was not released, and the paper does
  not give the number of resamples, the resampling scheme or the p-value formula. We assumed:
  - lesions resampled with replacement within each tone group (B = 10,000);
  - a two-sided percentile p-value;
  - BH adjustment over the 10 pairs for each model and imaging condition.

  Two alternatives (a recentred bootstrap null, and BH over both conditions together) changed whether a model
  passed (no significant F1 pair) in one case only: GPT-5.2 at medium effort with the revised prompt and
  dermoscopy had 1 significant pair instead of 0 under BH over both conditions. The count for the published results
  also moved (see below). We also ran the
  same test on sensitivity. To check the re-implementation, we applied it to the published results:
  the confusion matrix for each tone group can be rebuilt from the published recall and specificity, and it
  reproduces the published F1 and precision.
- **Power:** the minimum detectable difference (MDD) for each pair at 80% power (two-sided α = 0.05), and the
  number of malignant lesions per group needed to show equivalence.
- **Repeatability:**
  - proportion of lesions given the same label in all three runs;
  - Fleiss' κ;
  - per-lesion agreement of the earlier run with each re-run;
  - whether a tone-group pair's equivalence classification changed between runs.
- **Reasoning effort:** paired differences between GPT-5.2 at medium and at default effort.
- **Prompt:** paired differences between the revised and the original prompt for the same model and effort
  (original-prompt run 1 where there were three). The diagnosis each model named under the revised prompt was
  mapped by keyword to melanoma, BCC, SCC, actinic keratosis or other benign, and tabulated against the true
  diagnosis and tone group. For the revised prompt, ECE uses the confidence in the predicted label derived from
  the stated probability, so it is not strictly comparable with the original prompt's stated confidence.
- **Intervals:**
  - single proportions within diagnosis: Clopper–Pearson;
  - all other statistics: percentile bootstrap (B = 2,000). Lesions were resampled within tone × diagnosis
    strata with a fixed seed, and the same resamples were used for every model and run, so all comparisons
    are paired.

Bootstrap intervals for minima, ranges and ECE are biased, so we report them as approximate. We did not use the
bootstrap for proportions at 0% or 100%. No multiplicity adjustment was applied. The study was not
pre-registered, so all analyses are exploratory. The margin was chosen before the manuscript was written, and the
5-point results are shown for comparison. The re-runs were designed (models, repeats and the effort contrast)
after the earlier run had been analysed, and the revised prompt after the original-prompt re-runs had been
analysed.

---

## 3. Results

### 3.1 Reproduction and run-to-run variability
**Accuracy.** With dermoscopy alone, GPT-5.2's accuracy reproduced the published value in every run:
- published: 0.559;
- our earlier run: 0.561;
- three re-runs: 0.557, 0.557 and 0.563.

With the close-up the published accuracy was 0.609, against 0.648 in our earlier run and 0.633–0.661 in the
re-runs.

**Repeatability (Table 4).** Repeated runs agreed only moderately.
- Same label in all three runs: 84% of lesions for GPT-5.2 (Fleiss' κ 0.79 and 0.78) and 73–79% for Luna
  (κ 0.62–0.66).
- Labels changed most often in tone group 3, for every model and condition.
- The earlier run agreed with the re-runs (0.82–0.88) almost as well as the re-runs agreed with each other
  (0.82–0.90).

Variability was large enough to change fairness conclusions. For GPT-5.2 with the close-up, the number of tone
pairs exceeding the 10-point margin was 5, 1 and 5 in the three runs, and the classification of 4 of the 10 pairs
changed between runs.

### 3.2 A sensitivity gap behind the summary metrics
For GPT-5.2 at default settings with dermoscopy alone (run 1, Table 2):
- **Sensitivity by tone group (1–5):** 0.79 (95% CI 0.68–0.89), 0.81 (0.71–0.92), 0.31 (0.19–0.44),
  0.33 (0.21–0.46) and 0.33 (0.21–0.48).
- **Specificity** did not differ significantly (0.50–0.75; χ² p = 0.15).
- **With the close-up:** sensitivity was 0.87, 0.79, 0.52, 0.46 and 0.48, while specificity did not differ
  significantly (p = 0.49).

The same pattern appeared in all three runs and in our earlier run (Table 4; Supplementary Table S2). The gap runs
opposite to the usual concern: the model missed more cancers in the *lighter* groups.

In our runs the χ² test of sensitivity detects this gap (p < 0.001; Table 3). The original paper shows the same
pattern in its own table of results (its Table 2, "recall"):
- dermoscopy: 0.789, 0.833, 0.396, 0.375 and 0.479 in groups 1–5;
- with the close-up: 0.737, 0.729, 0.500, 0.458 and 0.521.

Its conclusion rested instead on accuracy, F1 score and Cohen's κ, and on pairwise tests of F1 that were not
significant after adjustment. The gap was visible in the original data. It was not the measure the conclusion
rested on.

Our re-runs matched the published accuracy but split it differently. Overall sensitivity and specificity were 0.50
and 0.61 in our run 1, against 0.565 and 0.552 published.

**We could not reproduce the original test result.** The original study reported no significant F1 difference
between tone groups after adjustment. We applied our re-implementation of its test to the confusion matrices rebuilt
from its own Table 2 (Table S5):
- **Dermoscopy:** 4 of 10 pairs differed significantly in F1. For example, group 2 had F1 0.721 and group 4 had
  0.400 (adjusted p < 0.001).
- **With the close-up:** no pair differed significantly in F1.

With the alternative settings, the dermoscopy count was 4 (recentred null) or 2 (BH over both conditions). Because the original code was not released, the difference may come from implementation details the paper does not
describe.

### 3.3 The gap is not explained by diagnosis mix
Tone groups 1–2 contain most melanomas, and groups 3–5 mostly keratinocyte cancers. Case mix is therefore an
obvious alternative explanation. The data do not support it.
- **Within BCC alone,** GPT-5.2 (default, dermoscopy) called malignant 19/20, 15/17, 7/30, 12/37 and 11/37
  lesions (0.95 → 0.23; Table S1). The BCC-only gap was 0.65–0.72 across the three runs.
- **SCC in groups 3–5** was also frequently missed: 7/14, 3/10 and 2/6 were called malignant.
- **After standardising** each group to the pooled diagnosis mix, sensitivity was 0.86, 0.81, 0.28, 0.48 and
  0.38. The gap was 0.59, against 0.50 unadjusted. The group-4 estimate depends on a single melanoma and should be
  read with caution.

So, among lesions with the same diagnosis, GPT-5.2 at default settings was far less likely to flag cancer in the
lighter tone groups. Six of the 10 tone-group pairs exceeded the 10-point margin in each of the three runs
(Table 3; Table 4).

### 3.4 The verdict depended on an unreported setting
GPT-5.2's default reasoning effort is "none". Raising it to "medium" changed the fairness picture
(Table 4, lower part; dermoscopy, medium minus default run 1, paired 95% CIs):
- **Overall sensitivity** rose from 0.50 to 0.80 (+0.30, 0.24 to 0.36), and **specificity** fell from 0.61 to
  0.40 (−0.21, −0.27 to −0.15).
- **Worst-group sensitivity** rose from 0.31 to 0.67 (+0.35, 0.25 to 0.50).
- **The gap** narrowed from 0.50 to 0.27 (−0.23, −0.40 to −0.10). The BCC-only gap narrowed from 0.72 to 0.43
  (−0.28, −0.48 to −0.12).
- **AUROC** changed little: 0.631 to 0.669 (+0.037, 0.001 to 0.077).

The close-up condition showed the same direction. The gap fell from 0.41 to 0.15 (−0.26, −0.43 to −0.12), and the
results were similar against each of the three default runs. Higher effort therefore mainly moved the model's
operating point toward calling lesions malignant. It improved ranking ability only slightly.

The disparity did not disappear. At medium effort with dermoscopy:
- BCC sensitivity was 17/30 (0.57) in group 3 and 24/37 (0.65) in group 4, against 20/20 and 16/17 in groups 1–2;
- the χ² test of sensitivity was still significant (p = 0.001);
- no tone pair could be shown equivalent.

The original study reported no reasoning setting, and the default is visible only in the API's response metadata.
Its fairness conclusion therefore rests on a setting that a reader could not have known.

### 3.5 "Not significant" did not mean "equal"
Three model–condition combinations would pass a conventional χ² test on sensitivity: GPT-5.2 at medium effort with
the close-up, Luna with the close-up, and Astra with dermoscopy (Section 3.6). The first two:
- **GPT-5.2 at medium effort, with the close-up.** Neither accuracy (χ² p = 0.22) nor sensitivity (p = 0.35)
  differed significantly. Yet sensitivity ranged from 0.75 to 0.90, BCC sensitivity from 0.73 to 1.00, and **none
  of the 10 pairs could be shown equivalent**.
- **Luna with the close-up.** Accuracy (p = 0.46) and sensitivity (p = 0.52) did not differ significantly, and
  sensitivity was non-significant in all three runs (p = 0.11–0.52). Sensitivity nevertheless ranged from 0.73 to
  0.87, and all 10 pairs were inconclusive in every run.
A third case shows the opposite risk. For **Luna with dermoscopy alone**, the accuracy difference was not
significant (p = 0.051), while two sensitivity pairs and four BCC pairs exceeded the margin.

**The original study's F1 test reached the same verdicts** (Table S5). Re-implemented and applied to our runs, it
found no significant F1 difference for:
- GPT-5.2 at medium effort, Luna and Astra, in both imaging conditions;
- every Luna run.

GPT-5.2 at default effort failed it in every run (5–6 of 10 pairs with dermoscopy, 1–6 with the close-up). The same
test applied to sensitivity told a different story. With dermoscopy, sensitivity differed significantly in 6 of 10
pairs for Luna and in 4 of 10 for GPT-5.2 at medium effort. F1, which averages sensitivity with precision, hid
these differences.

The reason is power. With 48 malignant lesions per group, the MDD between two groups at 80% power was 0.21–0.30
for GPT-5.2 and Luna (Table 3). Differences smaller than about 20–30 points would usually go undetected.
Showing equivalence within 10 points would need about 275 malignant lesions per group at a sensitivity of 0.80,
or 155 at 0.90. Within 5 points it would need 1,097 and 617. The whole subset contains 230 malignant lesions.

Across the four primary models and both imaging conditions (80 tone-group comparisons of sensitivity):
- **3** met equivalence at ±10 points, all for Astra with dermoscopy (groups 3, 4 and 5, each 46/48);
- **14** exceeded the margin (11 for GPT-5.2 at default effort, 1 at medium effort, 2 for Luna);
- **the remaining 63** were inconclusive.

None met equivalence at ±5 points.

### 3.6 Higher sensitivity moved the disparity to false alarms
GPT-6 Astra had the highest discrimination: AUROC 0.785 (95% CI 0.743–0.821) with dermoscopy, against 0.631 for
GPT-5.2 at default and 0.669 at medium effort (paired difference from medium 0.116, 0.080 to 0.151). With
dermoscopy:
- **Sensitivity** was near-uniform: 0.92, 0.90, 0.96, 0.96 and 0.96 (χ² p = 0.61).
- **Specificity** was 0.50, 0.57, 0.23, 0.48 and 0.34 (χ² p = 0.008).
- **Proportion called malignant** ranged from 0.67 in groups 1–2 to 0.87 in group 3.
- **Benign keratinocytic lesions** (seborrhoeic keratosis, lichen planus-like keratosis, solar lentigo) were
  mostly called malignant outside group 1. Correct benign calls were 13/24, 2/8, 4/27, 4/12 and 2/8.

By conventional significance tests this model would pass on sensitivity and accuracy (p = 0.31), and its AUROC
was the highest of any model with dermoscopy alone. Its errors
were not removed but moved: from missed cancers to unnecessary referrals, and unevenly across tone groups. It was
also the only model for which any pair could be shown equivalent, because its sensitivity was close to 1. The
MDD was 0.14–0.15 for Astra, against about 0.23 near a sensitivity of 0.80.

### 3.7 Calibration
All models were overconfident, i.e. stated confidence exceeded observed accuracy. Overall ECE was:
- GPT-5.2 at default: 0.13 (dermoscopy) and 0.10 (with close-up);
- GPT-5.2 at medium effort: 0.08 and 0.05;
- Luna: 0.12 and 0.07;
- Astra: 0.16 and 0.14.

For GPT-5.2 at default with dermoscopy, ECE was 0.13 and 0.04 in groups 1–2 but 0.15, 0.27 and 0.17 in
groups 3–5. In other words, the model was most overconfident where it missed the most cancers.

### 3.8 Melanoma
Only 10 melanomas fall in groups 3–5 (4, 1 and 5). Detection rates in groups 1–2 versus groups 3–5:
- GPT-5.2 at default, dermoscopy: 32/45 (0.71; 95% CI 0.56–0.84) vs 5/10 (0.50; 0.19–0.81);
- GPT-5.2 at default, with the close-up: 35/45 (0.78) vs 2/10 (0.20; 0.03–0.56);
- GPT-5.2 at medium effort, dermoscopy: 41/45 (0.91) vs 8/10 (0.80).

The 3–5 estimates are too imprecise for any conclusion. Because the models were asked only for a binary
malignancy call, these are detection rates, not melanoma-specific diagnoses. MILK10k cannot support a
melanoma-specific fairness comparison across skin tones.

### 3.9 A clearer prompt did not remove the gap
The original prompt does not say what counts as malignant or which images the model is given. One explanation
for the gap is that the model treated keratinocyte cancers in groups 3–5 as "not malignant" because the prompt
left the term undefined. The revised prompt addressed this (Section 2.2). Results are in Table 5.

**Most combinations shifted toward benign calls.** In five of the six model–condition combinations, the revised
prompt lowered sensitivity (by 0.13 to 0.37) and raised specificity (by 0.13 to 0.27).

**One combination improved.** GPT-5.2 at default effort with dermoscopy alone:
- sensitivity rose from 0.50 to 0.63 (+0.12, 95% CI 0.07 to 0.18), with specificity unchanged (0.61);
- worst-group sensitivity rose from 0.31 to 0.46 (+0.15, 0.04 to 0.29);
- the gap narrowed from 0.50 to 0.33 (−0.17, −0.35 to −0.03), but the χ² test of sensitivity was still
  significant (p = 0.002).

**With the close-up, the gap widened.** For GPT-5.2 at medium effort:
- worst-group sensitivity fell from 0.75 to 0.31 (−0.44, −0.58 to −0.31);
- the gap widened from 0.15 to 0.40 (+0.25, 0.06 to 0.43);
- BCC-only worst-group sensitivity fell from 0.73 to 0.23 (−0.50, −0.66 to −0.29).

For Luna with the close-up, worst-group sensitivity fell from 0.73 to 0.42 (−0.31, −0.44 to −0.19). In every
combination the worst group was tone group 3 or 4.

**Ranking ability barely changed.** AUROC changed by −0.042 to +0.014. Only one interval excluded zero (GPT-5.2
at default effort with the close-up, −0.042, −0.076 to −0.005). Like the effort setting, the prompt moved the
operating point rather than the ability to separate malignant from benign lesions.

**No pair was shown equivalent.** None of the 60 tone-group pairs met equivalence at ±10 points, and 0–3 pairs per
combination exceeded the margin. Luna repeated the pattern of Section 3.5: the χ² test of sensitivity was not
significant (p = 0.055 with dermoscopy, 0.054 with the close-up), yet sensitivity ranged from 0.52 to 0.77 and
from 0.42 to 0.71, and all 20 pairs were inconclusive.

**Calibration was worse.** ECE was 0.14–0.22, against 0.05–0.13 for the same models with the original prompt.
The two prompts elicit confidence differently, so this comparison is approximate.

**What the models named (Table S4).** Among malignant lesions, every lesion the model named melanoma, BCC or SCC
was called malignant, and every lesion given any other name was called benign. Missed cancers were therefore
misdiagnoses, not a misunderstanding of the word "malignant".
- **Actinic keratosis** was the name given to 27–75 missed malignant lesions per combination.
- **For Luna and for GPT-5.2 at medium effort, it was the main error for BCC.** Missed BCCs named actinic
  keratosis: Luna 42 of 45 (dermoscopy) and 51 of 61 (close-up); GPT-5.2 at medium effort 33 of 56 and 50 of 73.
  Almost all were in groups 3–5 (40 of 42, 46 of 51, 32 of 33 and 46 of 50).
- **For GPT-5.2 at default effort, other benign names were more common** than actinic keratosis among missed BCCs
  (36 vs 22 with dermoscopy, 40 vs 32 with the close-up). Most missed BCCs were again in groups 3–5.
- **SCCs** were also named actinic keratosis (3–19 per combination).

The 460 lesions include no actinic keratoses, so every one of these names was wrong. Because the revised prompt
defined actinic keratosis as benign, each of these misdiagnoses became a benign call. The original prompt asked for
no diagnosis, so these data cannot show whether the same confusion underlies the gap under the original prompt, or
how much of the drop in sensitivity the actinic keratosis instruction itself caused (Limitations).

---

## 4. Discussion

The conclusion that GPT-5.2's malignancy discrimination is stable across skin tones does not survive reanalysis.
At the settings the original study appears to have used, the model missed most cancers in three of the five tone
groups. This held in every one of our runs and within the same diagnosis.

More importantly, the reasons are general.
- A balanced design with 92 lesions per group cannot detect sensitivity gaps of 20–30 points.
- A non-significant test cannot show equivalence.
- Accuracy can stay flat while sensitivity and specificity move in opposite directions.
- A single run of a stochastic model is not a stable basis for a fairness claim.
- A fairness result can hinge on an inference setting that the evaluation does not report.

Each model illustrates a different way the standard design can mislead:
- **GPT-5.2 at default settings:** a large within-diagnosis sensitivity gap that summary metrics did not
  foreground;
- **GPT-5.2 at medium effort and Luna:** non-significant differences that were nonetheless not shown to be equal;
- **Astra:** uniform sensitivity achieved by over-calling, with uneven specificity.

**Reasoning effort as a hidden variable.** Changing one setting, without changing the model, prompt or images,
moved worst-group sensitivity by 35 points and halved the gap. The model's ability to rank lesions (AUROC) barely
changed. What changed was its threshold: at the default, GPT-5.2 called fewer lesions malignant overall, and the
cases it stopped flagging were concentrated in tone groups 3–5.

We cannot tell from these data why the default setting falls hardest on those groups. The finding does have two
practical consequences.
1. An evaluation of a hosted model should report every setting the API returns, not only those it sets
   explicitly.
2. Provider defaults can change without notice, so a fairness verdict is specific to the date and configuration
   of the run.

**Prompt wording as a second hidden variable.** A prompt that defined malignancy and asked for a diagnosis did not
remove the gap. It changed where each model drew the line, in opposite directions for different models and
settings, while AUROC stayed almost the same. For GPT-5.2 at medium effort with the close-up, the gap was among the
smallest in the study under the original prompt (0.15) and among the largest under the revised one (0.40). A
fairness verdict obtained with one prompt therefore does not carry over to another, even for the same model.

Asking for a diagnosis was useful for a different reason: it showed what the errors were. Missed BCCs in groups
3–5 were often named actinic keratosis or another benign lesion. This suggests a specific diagnostic confusion,
concentrated in those groups, rather than uncertainty about the task. Whether the same confusion drives the gap
under the original prompt cannot be tested with these data.

**Why lighter tone groups fared worse for GPT-5.2.** We cannot say. Diagnosis does not explain it, but the
following could, and none is recorded in a form we could analyse:
- BCC subtype;
- anatomical site, missing for 173 of 460 lesions;
- the contributing clinic or camera;
- errors in the image-estimated tone label.

This matters for interpretation. "Skin tone" in an image-derived label can stand in for lesion appearance or
acquisition context. A fairness audit should report such disparities but should not attribute them to skin tone
itself without further evidence.

**Proposed minimum reporting items for skin-tone audits of diagnostic AI** (Box 1):
1. Report sensitivity and specificity per tone group with CIs and full confusion matrices, not only accuracy,
   F1 or AUROC.
2. Use worst-group sensitivity as the headline fairness metric.
3. Report the diagnosis mix per tone group, plus within-diagnosis or diagnosis-standardised sensitivity.
4. State an equivalence margin in advance and test equivalence. Never infer equality from non-significance.
5. Report the minimum detectable difference, or the sample size needed for the chosen margin.
6. Report the positive-call rate and calibration by tone group, so that over-calling is visible.
7. For stochastic models, use repeated runs and report per-lesion agreement and the range of fairness metrics.
8. Report the exact model version, every inference setting returned by the provider (including reasoning
   effort), the full prompt text, and the run dates.
9. Report how tone was labelled (image-estimated vs clinician-rated) and avoid claims about race.

**Limitations.**
- Three runs per setting for GPT-5.2 and Luna, and one each for GPT-5.2 at medium effort and for Astra. Astra's
  results combine two runs on different dates.
- Only two reasoning-effort levels were compared, for one model.
- The revised prompt was run once per model and setting, and not for Astra. It changed several things at once
  (image description, malignancy definition, diagnosis and probability requested, structured output), so we
  cannot attribute its effect to any one change. In particular, it defined actinic keratosis as benign. Some
  missed cancers might have been called malignant had the model been left to decide. An arm without that
  sentence would separate the two, and was not run because of cost.
- Luna and Astra are identified only by alias, without dated snapshots.
- Tone was estimated from images, not clinician-rated.
- Images were specialist dermoscopy and close-ups, not the phone photographs that under-served patients would
  more likely take.
- MILK10k images are publicly available, so training-data contamination cannot be excluded.
- 44 lesions lacked histopathology.
- The analyses were exploratory and not pre-registered, the re-runs were designed after the earlier run was
  analysed, and no multiplicity adjustment was made.
- The equivalence sample sizes assume independent groups and no true difference.
- Our re-implementation of the original study's test rests on assumptions about details the paper does not
  report.

These limitations bear mainly on the size and cause of the disparities. They do not bear on the central
methodological point, which follows from the design.

**Conclusion.** A balanced sample and a non-significant test are not evidence that a model is fair. In this case
they hid:
- a large, reproducible sensitivity gap in one model at its default settings;
- inconclusive comparisons in others;
- a shift to uneven over-calling in a third.

The size of the gap also depended on a setting the original evaluation did not report, and on the wording of the
prompt. Skin-tone audits of
diagnostic AI should report worst-group sensitivity, control for diagnosis, test equivalence against a stated
margin, report their power, repeat their runs and record every inference setting.

---

## Data and code availability
Analysis code, per-lesion model outputs, full request/response logs and all tables: [REPOSITORY URL]. One command
(`python analysis/run_all.py`) regenerates every table from the raw outputs. The original inference pipeline and
lesion list are from github.com/qwangmsk/Melanoma-Detect. MILK10k images are available from the ISIC Archive
under CC-BY-NC.

## Acknowledgements
We thank Frederickson, Adunyah and Wang for releasing their code and lesion list; the original inference pipeline
is theirs. The earlier (pilot) run was carried out by AI-4AI Computer Vision Group 2. [NOTE: other
acknowledgements on hold]

## References
Entries marked *(repo)* are taken from the original authors' repository README, with the DOI or PMID given there;
complete the bibliographic details from the DOI. Entries marked *(memory)* were written from memory, not looked up,
and must be checked against PubMed or the publisher before submission.

1. Shifai et al. [Title, full authors, year and pages to confirm]. J Am Acad Dermatol.
   doi:10.1016/j.jaad.2023.12.062. PMID 38244612. *(repo: README says this study benchmarked GPT-4V on 50
   melanomas and 50 naevi from ISIC)*
2. [Authors, title, journal and year to confirm]. doi:10.2196/67551. PMID 40117499. *(repo: README says this
   study evaluated GPT-4T and GPT-4o on 500 HAM10K dermoscopic images)*
3. Wang Q, Amugo I, Rajakaruna H, Irudayam MJ, Xie H, Shanker A, Adunyah SE. Evaluating GPT-5 for melanoma
   detection using dermoscopic images. Diagnostics. 2025;15:3052. doi:10.3390/diagnostics15233052. *(repo)*
4. Adamson AS, Smith A. Machine learning and health care disparities in dermatology. JAMA Dermatol.
   2018;154(11):1247–1248. *(memory)*
5. Wen D, Khan SM, Ji Xu A, et al. Characteristics of publicly available skin cancer image datasets: a
   systematic review. Lancet Digit Health. 2022;4(1):e64–e74. *(memory)*
6. Daneshjou R, Vodrahalli K, Novoa RA, et al. Disparities in dermatology AI performance on a diverse, curated
   clinical image set. Sci Adv. 2022;8(32):eabq6147. *(memory)*
7. Frederickson KL, Adunyah SE, Wang Q. Evaluation of GPT-5.2 for melanoma detection across skin tones. Front
   Med (Lausanne). 2026;13:1816102. doi:10.3389/fmed.2026.1816102. *(repo)*
8. Schuirmann DJ. A comparison of the two one-sided tests procedure and the power approach for assessing the
   equivalence of average bioavailability. J Pharmacokinet Biopharm. 1987;15(6):657–680. *(memory)*
9. Lakens D. Equivalence tests: a practical primer for t tests, correlations, and meta-analyses. Soc Psychol
   Personal Sci. 2017;8(4):355–362. *(memory)*
10. Newcombe RG. Interval estimation for the difference between independent proportions: comparison of eleven
    methods. Stat Med. 1998;17(8):873–890. *(memory)*
11. MILK10k dataset. ISIC Archive. https://api.isic-archive.com/doi/milk10k/ *(repo; formal dataset citation
    to confirm on that page)*

## Figures (`paper/figures/`, PNG 300 dpi + PDF; generated by `analysis/figures.py`)
- **Figure 1** (`fig1_sens_spec_by_tone`). Sensitivity and specificity by tone group with 95% CIs, for each model
  and imaging condition.
- **Figure 2** (`fig2_gpt52_case_mix_and_effort`). GPT-5.2, dermoscopy: crude, BCC-only and
  diagnosis-standardised sensitivity by tone group, at default and medium reasoning effort.
- **Figure 3** (`fig3_pairwise_equivalence`). All tone-group pairwise differences in sensitivity with Newcombe 90%
  CIs against ±10 and ±5 point equivalence bands, coloured by classification.
- **Figure 4** (`fig4_repeat_runs`). Per-tone sensitivity in the three repeated runs (GPT-5.2 and Luna).
- **Figure 5** (`fig5_power`). Minimum detectable difference and required sample size against sensitivity, with
  this study's per-group sample size marked.

## Tables
- Table 1 — `paper/tables/table1_cohort.md`
- Table 2 — `paper/tables/table2_per_tone.md`
- Table 3 — `paper/tables/table3_fairness_tests.md`
- Table 4 — `paper/tables/table4_repeats_effort.md`
- Table 5 — `paper/tables/table5_revised_prompt.md`
- Table S1 — `paper/tables/tableS1_by_diagnosis.md`
- Table S5 (original study's test, re-implemented) — `paper/tables/tableS5_original_test.md`
- Tables S2–S3 (earlier run) — `paper/tables/tableS2_pilot_per_tone.md`, `paper/tables/tableS3_pilot_fairness_tests.md`
- Table S4 (revised prompt, diagnoses named) — `paper/tables/tableS4_revised_named_dx.md`
