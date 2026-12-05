# Supplementary Methods

Detail moved out of the main text when the manuscript was trimmed (v0.5). Nothing here is new; it is the text
of `paper/manuscript_v0.4_untrimmed.md`, Sections 2.1–2.3, lightly reorganised.

## S1. Requests and logging
Each request was a single user message sent through the OpenAI Responses API. It contained the prompt and the
dermoscopic image, plus the clinical close-up in the second condition (original JPEG files, base64-encoded). As in
the original study, no system prompt, temperature or token limit was set. My runner checks the original prompt
character for character against the authors' script before any call.

For every call I logged:
- the request settings;
- the model identifier and settings returned by the API, including reasoning effort and temperature;
- the raw response text and token usage;
- every retry.

All 6,960 calls in the original-prompt re-runs returned a valid label and confidence. One call failed with a
transient server error and succeeded on retry. All 2,760 revised-prompt calls returned valid output at the first
attempt. The API reported temperature 1.0 for all runs.

## S2. Models
- **GPT-5.2** (`gpt-5.2`; the API returned snapshot `gpt-5.2-2025-12-11`). Default reasoning effort "none",
  confirmed by the API in every response.
- **GPT-5.6 Luna** (`gpt-5.6-luna`), described by the provider as a cost-optimised model. Default effort "medium".
- **GPT-6 Astra** (`gpt-6-astra`). Default effort "medium". The first 200 lesions come from the earlier run and the
  remaining 260 from the re-run, so its two halves were obtained on different dates.

Luna and Astra are identified only by alias, because the API returned no dated snapshot for them.

## S3. Earlier (pilot) run
About three months before the re-runs (around September 2026; the exact date was not recorded), AI-4AI Computer
Vision Group 2 ran the authors' script once per lesion (Astra on the first 200 lesions only) without logging
settings or retries. Because settings were not logged, model identity rests on the group's run records. For Luna,
the label agreement of that run with the Luna re-runs (0.82) equals the agreement between Luna re-runs (0.82),
which is consistent with those records. Results: Supplementary Tables S2–S3.

## S4. Revised prompt
The revised prompt:
- told the model which images it was given (one dermoscopic image, or a dermoscopic image and a clinical
  close-up, with a text label before each image);
- defined malignant as melanoma (including in situ), basal cell carcinoma, or squamous cell carcinoma (including
  in situ / Bowen's disease and keratoacanthoma), and everything else, including actinic keratosis, as benign;
- asked for the single most likely diagnosis, the label, and the probability that the lesion is malignant.

Output was constrained to a strict JSON schema. The full text is in `analysis/run_models.py`. P(malignant) was the
stated probability. The label and the probability disagreed (probability on the other side of 0.5) for 3 of the
2,760 calls, all Luna; I kept the model's label. The named diagnosis was mapped by keyword to melanoma, BCC, SCC,
actinic keratosis or other benign. ECE for the revised prompt uses the confidence in the predicted label derived
from the stated probability, so it is not strictly comparable with the original prompt's stated confidence.

## S5. The original study's test, re-implemented
Pairwise bootstrap comparisons of F1 score between tone groups, with Benjamini–Hochberg (BH) adjustment. The
original code for this test was not released, and the paper does not give the number of resamples, the resampling
scheme or the p-value formula. I assumed:
- lesions resampled with replacement within each tone group (B = 10,000);
- a two-sided percentile p-value;
- BH adjustment over the 10 pairs for each model and imaging condition.

Two alternatives (a recentred bootstrap null, and BH over both conditions together) changed whether a model passed
(no significant F1 pair) in one case only: GPT-5.2 at medium effort with the revised prompt and dermoscopy had 1
significant pair instead of 0 under BH over both conditions. For the published results, the dermoscopy count was 4
(recentred null) or 2 (BH over both conditions). I also ran the same test on sensitivity.

To check the re-implementation, I applied it to the published results: the confusion matrix for each tone group
can be rebuilt from the published recall and specificity, and it reproduces the published F1 and precision.

## S6. Statistical details
- Calibration: expected calibration error (ECE), stated confidence against observed accuracy, five equal-width
  bins on [0.5, 1].
- Within-diagnosis groups: melanoma, BCC, and SCC including in-situ SCC and keratoacanthoma. BCC is the only
  diagnosis with at least 17 lesions in every tone group.
- Diagnosis-standardised sensitivity: direct standardisation to the pooled malignant diagnosis mix.
- Single proportions within diagnosis: Clopper–Pearson intervals. All other intervals: percentile bootstrap
  (B = 2,000), lesions resampled within tone × diagnosis strata with a fixed seed; the same resamples were used for
  every model and run, so all comparisons are paired. Bootstrap intervals for minima, ranges and ECE are biased and
  reported as approximate. The bootstrap was not used for proportions at 0% or 100%.
- Power: minimum detectable difference (MDD) for each pair at 80% power (two-sided α = 0.05), and the number of
  malignant lesions per group needed to show equivalence (assuming independent groups and no true difference).
- Repeatability: proportion of lesions with the same label in all three runs; Fleiss' κ; per-lesion agreement of
  the earlier run with each re-run; changes in a pair's equivalence classification between runs.
