## Table 4. Run-to-run variability and the effect of GPT-5.2's reasoning-effort setting

| Model | Images | Worst-group sens. | Sens. gap | BCC-only gap | χ² p, sensitivity | Pairs exceeding ±10 pp | Pairs equivalent ±10 pp | Same label in 3 runs | Fleiss κ | Pair classes that change | Agreement with pilot run |
|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5.2 | Dermoscopy | 0.25–0.31 | 0.50–0.57 | 0.65–0.72 | 0.000–0.000 | 6–6 | 0–0 | 0.84 | 0.79 | 0 | 0.88 (re-runs: 0.90) |
| GPT-5.2 | Dermoscopy + close-up | 0.46–0.52 | 0.33–0.41 | 0.45–0.57 | 0.000–0.003 | 1–5 | 0–0 | 0.84 | 0.78 | 4 | 0.87 (re-runs: 0.89) |
| GPT-5.6 Luna | Dermoscopy | 0.65–0.71 | 0.21–0.29 | 0.37–0.40 | 0.000–0.023 | 0–2 | 0–0 | 0.79 | 0.66 | 2 | 0.84 (re-runs: 0.86) |
| GPT-5.6 Luna | Dermoscopy + close-up | 0.62–0.73 | 0.14–0.21 | 0.25–0.41 | 0.108–0.517 | 0–0 | 0–0 | 0.73 | 0.62 | 0 | 0.82 (re-runs: 0.82) |

| Images | Measure | Effort none | Effort medium | Difference (95% CI) |
|---|---|---|---|---|
| Dermoscopy | sensitivity overall | 0.50 | 0.80 | 0.30 (0.24–0.36) |
| Dermoscopy | specificity overall | 0.61 | 0.40 | -0.21 (-0.27 to -0.15) |
| Dermoscopy | worst-group sensitivity | 0.31 | 0.67 | 0.35 (0.25–0.50) |
| Dermoscopy | sensitivity gap (max-min) | 0.50 | 0.27 | -0.23 (-0.40 to -0.10) |
| Dermoscopy | BCC-only worst group | 0.23 | 0.57 | 0.33 (0.17–0.50) |
| Dermoscopy | BCC-only gap (max-min) | 0.72 | 0.43 | -0.28 (-0.48 to -0.12) |
| Dermoscopy + close-up | sensitivity overall | 0.61 | 0.84 | 0.23 (0.18–0.28) |
| Dermoscopy + close-up | specificity overall | 0.65 | 0.51 | -0.14 (-0.20 to -0.08) |
| Dermoscopy + close-up | worst-group sensitivity | 0.46 | 0.75 | 0.29 (0.21–0.44) |
| Dermoscopy + close-up | sensitivity gap (max-min) | 0.41 | 0.15 | -0.26 (-0.43 to -0.12) |
| Dermoscopy + close-up | BCC-only worst group | 0.40 | 0.73 | 0.33 (0.22–0.51) |
| Dermoscopy + close-up | BCC-only gap (max-min) | 0.55 | 0.27 | -0.28 (-0.48 to -0.13) |
| Dermoscopy | AUROC |  |  | 0.037 (0.001–0.077) |
| Dermoscopy + close-up | AUROC |  |  | 0.031 (-0.004 to 0.067) |

Top: ranges over three independent runs with the API-default reasoning effort (GPT-5.2: none; Luna: medium). 'Pair classes that change': tone pairs whose classification at ±10 pp (equivalent / exceeds / inconclusive) differs between runs. Agreement: mean per-lesion label agreement of the earlier pilot run with each re-run, and of re-runs with each other. Bottom: GPT-5.2 with reasoning effort set to medium (one run) minus effort none (repeat 1); paired stratified bootstrap. Percentile intervals for worst-group and gap statistics are approximate.
