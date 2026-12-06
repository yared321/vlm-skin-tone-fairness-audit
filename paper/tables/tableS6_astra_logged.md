## Table S6. GPT-6 Astra: logged lesions only

| Lesions | Images | Malignant per tone group | AUROC (95% CI) | Sensitivity by tone | χ² p (sens.) | Specificity by tone | χ² p (spec.) | Called malignant | Sens. pairs equivalent (±10 pp) |
|---|---|---|---|---|---|---|---|---|---|
| All 460 (primary) | Dermoscopy | 38/48/48/48/48 | 0.785 (0.743–0.821) | 0.92/0.90/0.96/0.96/0.96 | 0.606 | 0.50/0.57/0.23/0.48/0.34 | 0.008 | 0.67–0.87 | 3 / 10 |
| All 460 (primary) | Dermoscopy + close-up | 38/48/48/48/48 | 0.817 (0.781–0.849) | 0.95/0.83/0.96/1.00/0.92 | 0.022 | 0.57/0.70/0.36/0.55/0.48 | 0.024 | 0.58–0.80 | 0 / 10 |
| 260 logged lesions | Dermoscopy | 18/31/27/31/25 | 0.776 (0.726–0.823) | 0.89/0.87/0.96/0.97/0.92 | 0.558 | 0.61/0.58/0.22/0.38/0.44 | 0.030 | 0.57–0.87 | 0 / 10 |
| 260 logged lesions | Dermoscopy + close-up | 18/31/27/31/25 | 0.809 (0.762–0.850) | 0.94/0.84/0.96/1.00/0.88 | 0.128 | 0.58/0.74/0.33/0.46/0.64 | 0.051 | 0.61–0.81 | 0 / 10 |
| 200 pilot lesions | Dermoscopy | 20/17/21/17/23 | 0.793 (0.739–0.843) | 0.95/0.94/0.95/0.94/1.00 | 0.857 | 0.33/0.56/0.24/0.60/0.21 | 0.025 | 0.64–0.90 | 0 / 10 |
| 200 pilot lesions | Dermoscopy + close-up | 20/17/21/17/23 | 0.824 (0.777–0.872) | 0.95/0.82/0.95/1.00/0.96 | 0.260 | 0.57/0.68/0.41/0.65/0.26 | 0.041 | 0.52–0.86 | 0 / 10 |

GPT-6 Astra at medium reasoning effort. In the primary analysis, 200 lesions come from the earlier pilot run (AI-4AI Computer Vision Group 2), whose settings were not logged; the other 260 come from the logged December 2026 run. Values by tone are for tone groups 1–5. Each subset has its own stratified bootstrap (tone × diagnosis, B = 2,000; seeds 20261206 for the 260, 20261205 for the 200). Pair classification uses crude sensitivity and Newcombe intervals, as in Table 3. The two subsets contain different lesions, so a difference between them can reflect case mix as well as the run. Source: `analysis/outputs/astra_subsets_*.csv`.
