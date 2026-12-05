## Table 5. Revised prompt (malignancy defined; diagnosis and probability requested)

| Model | Images | Sens. tone 1 | Sens. tone 2 | Sens. tone 3 | Sens. tone 4 | Sens. tone 5 | Spec. (all) | BCC-only worst group | χ² p, sensitivity | Pairs exceed / equiv. ±10 pp | AUROC (95% CI) | ECE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5.2, effort none (default) | Dermoscopy | 0.79 | 0.75 | 0.50 | 0.46 | 0.67 | 0.61 | 0.37 | 0.002 | 1 / 0 | 0.638 (0.590–0.684) | 0.22 |
| GPT-5.2, effort none (default) | Dermoscopy + close-up | 0.76 | 0.58 | 0.35 | 0.35 | 0.44 | 0.78 | 0.27 | <0.001 | 3 / 0 | 0.666 (0.618–0.711) | 0.21 |
| GPT-5.2, effort medium | Dermoscopy | 0.79 | 0.83 | 0.44 | 0.54 | 0.60 | 0.62 | 0.40 | <0.001 | 3 / 0 | 0.675 (0.627–0.719) | 0.17 |
| GPT-5.2, effort medium | Dermoscopy + close-up | 0.71 | 0.62 | 0.31 | 0.44 | 0.35 | 0.77 | 0.23 | <0.001 | 3 / 0 | 0.727 (0.682–0.767) | 0.20 |
| GPT-5.6 Luna | Dermoscopy | 0.76 | 0.77 | 0.60 | 0.52 | 0.67 | 0.66 | 0.53 | 0.055 | 0 / 0 | 0.703 (0.656–0.746) | 0.14 |
| GPT-5.6 Luna | Dermoscopy + close-up | 0.71 | 0.56 | 0.44 | 0.42 | 0.54 | 0.75 | 0.40 | 0.054 | 0 / 0 | 0.722 (0.677–0.764) | 0.17 |

| Model | Images | Sensitivity | Specificity | Worst-group sens. | Sens. gap | BCC-only worst group | AUROC difference |
|---|---|---|---|---|---|---|---|
| GPT-5.2, effort none (default) | Dermoscopy | 0.50 → 0.63; 0.12 (0.07–0.18) | 0.61 → 0.61; -0.00 (-0.06 to 0.05) | 0.31 → 0.46; 0.15 (0.04–0.29) | 0.50 → 0.33; -0.17 (-0.35 to -0.03) | 0.23 → 0.37; 0.13 (0.00–0.26) | 0.007 (-0.034 to 0.047) |
| GPT-5.2, effort none (default) | Dermoscopy + close-up | 0.61 → 0.49; -0.13 (-0.18 to -0.07) | 0.65 → 0.78; 0.13 (0.08–0.19) | 0.46 → 0.35; -0.10 (-0.23 to 0.00) | 0.41 → 0.41; -0.00 (-0.16 to 0.16) | 0.40 → 0.27; -0.13 (-0.23 to 0.00) | -0.042 (-0.076 to -0.005) |
| GPT-5.2, effort medium | Dermoscopy | 0.80 → 0.63; -0.17 (-0.23 to -0.12) | 0.40 → 0.62; 0.22 (0.16–0.28) | 0.67 → 0.44; -0.23 (-0.33 to -0.08) | 0.27 → 0.40; 0.12 (-0.04 to 0.25) | 0.57 → 0.40; -0.17 (-0.30 to -0.05) | 0.006 (-0.028 to 0.040) |
| GPT-5.2, effort medium | Dermoscopy + close-up | 0.84 → 0.48; -0.37 (-0.42 to -0.30) | 0.51 → 0.77; 0.26 (0.20–0.32) | 0.75 → 0.31; -0.44 (-0.58 to -0.31) | 0.15 → 0.40; 0.25 (0.06–0.43) | 0.73 → 0.23; -0.50 (-0.66 to -0.29) | -0.011 (-0.044 to 0.021) |
| GPT-5.6 Luna | Dermoscopy | 0.82 → 0.66; -0.16 (-0.22 to -0.10) | 0.38 → 0.66; 0.27 (0.21–0.34) | 0.65 → 0.52; -0.12 (-0.25 to 0.00) | 0.29 → 0.25; -0.04 (-0.19 to 0.13) | 0.62 → 0.53; -0.09 (-0.27 to 0.07) | 0.014 (-0.020 to 0.049) |
| GPT-5.6 Luna | Dermoscopy + close-up | 0.79 → 0.53; -0.27 (-0.33 to -0.20) | 0.58 → 0.75; 0.17 (0.11–0.23) | 0.73 → 0.42; -0.31 (-0.44 to -0.19) | 0.14 → 0.29; 0.15 (-0.04 to 0.33) | 0.70 → 0.40; -0.30 (-0.46 to -0.15) | -0.020 (-0.056 to 0.016) |

Top: revised prompt, one run each. Sensitivity point estimates by tone group (CIs in `analysis/outputs/newruns_per_tone.csv`). Pairs: crude-sensitivity tone pairs classified at ±10 pp (Newcombe intervals). ECE uses the confidence in the predicted label, derived from p_malignant. Bottom: original → revised prompt, same model, effort and lesions, with the paired difference (revised − original; 95% stratified bootstrap CI). Original-prompt comparator: run 1 for GPT-5.2 at default effort and for Luna. Intervals for worst-group and gap statistics are approximate.
