# Phase 2 summary — does "fair across skin tones" survive?

Group 2 reanalysis of existing outputs, 2026-12-04. No new API calls. Every number below comes from
`analysis/outputs/phase2_*.csv`; regenerate everything with `python analysis/run_all.py`.
Task: malignancy discrimination (melanoma is a sub-analysis). Tone = MILK10k `skin_tone_class`, estimated from the
image (1 = darkest after merging 0, 5 = lightest). This is skin tone, not race.

## Verdict
**No.** On these outputs the conclusion "performance is stable across skin tones" does not hold for GPT-5.2.
More generally, this design (92 lesions per group, a "no significant difference" test) cannot show fairness for
any model: it can neither detect gaps of about 25 percentage points (pp) nor support an equivalence claim.

## Findings
1. **A large sensitivity gap is hidden behind accuracy.** GPT-5.2 (our run, dermoscopy only, 460 lesions)
   sensitivity by tone group is 0.79 / 0.81 / 0.33 / 0.35 / 0.29. The worst group is 0.29 and the gap is 0.52.
   Specificity does not differ significantly (p = 0.17). The gap is smaller with the close-up but still present
   (0.87 / 0.79 / 0.56 / 0.48 / 0.52). Sensitivity is LOWER in the lighter groups 3–5, not the darker ones.
2. **Case mix does not explain it.** Within BCC alone (17–37 BCCs per group), GPT-5.2 detects
   18/20, 15/17, 10/30, 13/37 and 10/37 (0.90 → 0.27). After standardising to the pooled diagnosis mix, the
   sensitivity gap is 0.58, against 0.52 unadjusted. The gap survives every adjustment we can make with these data.
   Not ruled out: confounders correlated with tone such as BCC subtype (e.g. pigmented vs non-pigmented),
   anatomical site, contributing clinic or camera, and error in the image-estimated tone label.
3. **"Not significant" does not mean "equal".** For GPT-5.6 Luna with close-up, the chi-square test across tones
   is non-significant (p = 0.19), yet sensitivity spans 0.69–0.85 and BCC-only sensitivity spans 0.57–0.94.
   With 48 malignant lesions per group, the minimum detectable difference at 80% power is 0.23–0.30.
4. **No equivalence anywhere.** Across all models and both conditions, no pair of tone groups is equivalent at
   a 5 pp or 10 pp margin (TOST using Newcombe 90% intervals). An equivalence claim would need about
   280–430 malignant lesions per group at a 10 pp margin, or 1,100–1,700 at 5 pp, at the sensitivities seen here
   (`phase2_mdd.csv`, `phase2_sample_size_generic.csv`). The whole MILK10k subset has 230.
5. **Newer models trade the gap for over-calling.** GPT-6 Astra (only 200 lesions, not tone-balanced) has
   near-uniform sensitivity (0.94–1.00) but specificity of 0.33 / 0.56 / 0.24 / 0.60 / 0.21 (chi-square p = 0.025),
   calling 64–90% of lesions malignant depending on the group. Benign keratinocytic lesions are almost always
   called malignant (1/10 correct in tone 3, 0/4 in tone 5). In this model the disparity has moved from
   missed cancers to false alarms.
6. **Calibration also differs by tone.** Every model is overconfident (overall ECE 0.07–0.18; Astra is the worst).
   For GPT-5.2 dermoscopy-only, ECE is 0.01–0.05 in groups 1–2 and 0.20–0.23 in groups 4–5.
7. **Melanoma cannot be compared across tones.** 45 of the 55 melanomas are in groups 1–2, with only 4 / 1 / 5 in
   groups 3–5. Pooled, GPT-5.2 flags 33/45 melanomas in groups 1–2 versus 3/10 in groups 3–5, but the 3–5 estimate
   is uninformative (95% CI 0.07–0.65). AUROC for melanoma vs benign is estimable only for groups 1–2 pooled.
   The outputs are binary, so this is "melanoma called malignant", not a melanoma-vs-other-malignancy test.
8. **One run is not enough.** Our GPT-5.2 run and the authors' run used the same images and prompt. The authors
   report sensitivity of 0.375–0.833 across tones; ours is 0.29–0.81. On our run even their own accuracy test is
   significant (chi-square p = 0.001). Variation between runs is large enough to change the conclusion.

## Limitations
- There is one run per lesion. Luna's close-up file is *assumed* to be Luna (NOTES.md Q2). Astra covers only the
  first 200 lesions in file order.
- 44 lesions have no histopathology (42 of them benign).
- In the standardisation, some cells have n = 1 (melanoma in tone 4, SCC in tone 1). Their CIs are too narrow
  (flagged in `phase2_standardised.csv`). The BCC-only analysis is the robust check.
- Percentile-bootstrap CIs are biased for worst-group, gap and ECE statistics, and break down for cells at
  0% or 100%. TOST decisions therefore use Newcombe intervals. There is no correction for testing 10 tone pairs.

## What this means for the paper
The finding is about the audit method: tone-balanced counts plus a non-significant test let a 50-point
within-diagnosis sensitivity gap pass as "stable". The protocol (Phase 3) should use:
- worst-group sensitivity and within-diagnosis sensitivity as primary outcomes;
- equivalence testing with a pre-registered margin and Newcombe intervals;
- a sample-size calculation (a 10 pp margin needs about 300–430 malignant lesions per group);
- specificity, positive-prediction rate and calibration by tone, so that over-calling is visible;
- repeated runs per lesion.
