## Table S5. The original study's test, re-implemented

| Model | Images | F1 range | F1 pairs significant (BH) | Sensitivity range | Sensitivity pairs significant (BH) |
|---|---|---|---|---|---|
| Original study, published results† | Dermoscopy | 0.40–0.72 | 4 / 10 | 0.38–0.83 | 6 / 10 |
| Original study, published results† | Dermoscopy + close-up | 0.50–0.69 | 0 / 10 | 0.46–0.74 | 0 / 10 |
| GPT-5.2, effort none (default) | Dermoscopy | 0.37–0.74 | 6 / 10 | 0.31–0.81 | 6 / 10 |
| GPT-5.2, effort none (default) | Dermoscopy + close-up | 0.49–0.77 | 6 / 10 | 0.46–0.87 | 6 / 10 |
| GPT-5.2, effort medium | Dermoscopy | 0.58–0.78 | 0 / 10 | 0.67–0.94 | 4 / 10 |
| GPT-5.2, effort medium | Dermoscopy + close-up | 0.67–0.77 | 0 / 10 | 0.75–0.90 | 0 / 10 |
| GPT-5.6 Luna | Dermoscopy | 0.58–0.77 | 0 / 10 | 0.65–0.94 | 6 / 10 |
| GPT-5.6 Luna | Dermoscopy + close-up | 0.69–0.75 | 0 / 10 | 0.73–0.87 | 0 / 10 |
| GPT-6 Astra | Dermoscopy | 0.70–0.79 | 0 / 10 | 0.90–0.96 | 0 / 10 |
| GPT-6 Astra | Dermoscopy + close-up | 0.74–0.83 | 0 / 10 | 0.83–1.00 | 1 / 10 |
| GPT-5.2, effort none (default), revised prompt | Dermoscopy | 0.49–0.70 | 0 / 10 | 0.46–0.79 | 4 / 10 |
| GPT-5.2, effort none (default), revised prompt | Dermoscopy + close-up | 0.45–0.75 | 3 / 10 | 0.35–0.76 | 5 / 10 |
| GPT-5.2, effort medium, revised prompt | Dermoscopy | 0.51–0.74 | 0 / 10 | 0.44–0.83 | 5 / 10 |
| GPT-5.2, effort medium, revised prompt | Dermoscopy + close-up | 0.38–0.73 | 5 / 10 | 0.31–0.71 | 5 / 10 |
| GPT-5.6 Luna, revised prompt | Dermoscopy | 0.57–0.77 | 0 / 10 | 0.52–0.77 | 0 / 10 |
| GPT-5.6 Luna, revised prompt | Dermoscopy + close-up | 0.51–0.69 | 0 / 10 | 0.42–0.71 | 1 / 10 |

Pairwise bootstrap comparisons between tone groups, as described by the original study (its code was not released). Assumptions: lesions resampled within tone group, B = 10,000; two-sided percentile p-value; Benjamini–Hochberg over the 10 pairs per model and imaging condition; significance at 0.05. The original study tested F1 only; the sensitivity columns apply the same test to sensitivity. † Confusion matrices rebuilt from the published recall and specificity per tone group (these reproduce the published F1 and precision); the original study reported no significant F1 difference. Range of F1 pairs significant over the three repeated runs: GPT-5.2 · effort none, Dermoscopy: 5–6; GPT-5.2 · effort none, Dermoscopy + close-up: 1–6; GPT-5.6 Luna · effort medium, Dermoscopy: 0–0; GPT-5.6 Luna · effort medium, Dermoscopy + close-up: 0–0. Results with a recentred bootstrap null, or BH over both conditions, are in `analysis/outputs/f1test_summary.csv`.
