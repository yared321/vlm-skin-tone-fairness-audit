# Original study's test (pairwise bootstrap, BH-adjusted), re-implemented

Pairs significant at 0.05 out of 10. Primary: percentile p, BH over the 10 pairs.

| unit | condition | metric | est_min | est_max | min_p_raw | sig_raw | sig_bh10 | sig_bh20 | sig_centred_bh10 | min_p_bh10 |
|---|---|---|---|---|---|---|---|---|---|---|
| GPT-5.2 · effort medium | derm_only | F1 | 0.5818181818181818 | 0.7758620689655172 | 0.006 | 2 | 0 | 0 | 0 | 0.060 |
| GPT-5.2 · effort medium | derm_only | sensitivity | 0.6666666666666666 | 0.9375 | 0.001 | 4 | 4 | 4 | 4 | 0.006 |
| GPT-5.2 · effort medium | derm_plus_clin | F1 | 0.6728971962616822 | 0.7735849056603774 | 0.141 | 0 | 0 | 0 | 0 | 0.845 |
| GPT-5.2 · effort medium | derm_plus_clin | sensitivity | 0.75 | 0.8958333333333334 | 0.059 | 0 | 0 | 0 | 0 | 0.509 |
| GPT-5.2 · effort medium · revised prompt | derm_only | F1 | 0.5121951219512195 | 0.7407407407407407 | 0.005 | 2 | 0 | 1 | 0 | 0.052 |
| GPT-5.2 · effort medium · revised prompt | derm_only | sensitivity | 0.4375 | 0.8333333333333334 | 0.000 | 5 | 5 | 5 | 5 | 0.000 |
| GPT-5.2 · effort medium · revised prompt | derm_plus_clin | F1 | 0.38461538461538464 | 0.7297297297297297 | 0.000 | 6 | 5 | 4 | 5 | 0.000 |
| GPT-5.2 · effort medium · revised prompt | derm_plus_clin | sensitivity | 0.3125 | 0.7105263157894737 | 0.000 | 5 | 5 | 5 | 5 | 0.002 |
| GPT-5.2 · effort none · majority of 3 | derm_only | F1 | 0.35135135135135137 | 0.7358490566037735 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · majority of 3 | derm_only | sensitivity | 0.2708333333333333 | 0.8157894736842105 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · majority of 3 | derm_plus_clin | F1 | 0.5111111111111111 | 0.7619047619047619 | 0.002 | 4 | 4 | 4 | 4 | 0.014 |
| GPT-5.2 · effort none · majority of 3 | derm_plus_clin | sensitivity | 0.4791666666666667 | 0.8421052631578947 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 1 | derm_only | F1 | 0.37209302325581395 | 0.7428571428571429 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 1 | derm_only | sensitivity | 0.3125 | 0.8125 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 1 | derm_plus_clin | F1 | 0.4943820224719101 | 0.7676767676767676 | 0.000 | 6 | 6 | 6 | 6 | 0.004 |
| GPT-5.2 · effort none · rep 1 | derm_plus_clin | sensitivity | 0.4583333333333333 | 0.868421052631579 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 2 | derm_only | F1 | 0.37209302325581395 | 0.7090909090909091 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 2 | derm_only | sensitivity | 0.2916666666666667 | 0.8157894736842105 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 2 | derm_plus_clin | F1 | 0.5227272727272727 | 0.7572815533980582 | 0.004 | 1 | 1 | 1 | 1 | 0.038 |
| GPT-5.2 · effort none · rep 2 | derm_plus_clin | sensitivity | 0.4791666666666667 | 0.8125 | 0.000 | 5 | 4 | 4 | 4 | 0.004 |
| GPT-5.2 · effort none · rep 3 | derm_only | F1 | 0.32432432432432434 | 0.7358490566037735 | 0.000 | 6 | 5 | 5 | 5 | 0.000 |
| GPT-5.2 · effort none · rep 3 | derm_only | sensitivity | 0.25 | 0.8157894736842105 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · rep 3 | derm_plus_clin | F1 | 0.5555555555555556 | 0.7906976744186046 | 0.003 | 5 | 5 | 5 | 5 | 0.026 |
| GPT-5.2 · effort none · rep 3 | derm_plus_clin | sensitivity | 0.5208333333333334 | 0.8947368421052632 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.2 · effort none · revised prompt | derm_only | F1 | 0.4888888888888889 | 0.6990291262135923 | 0.011 | 2 | 0 | 0 | 0 | 0.108 |
| GPT-5.2 · effort none · revised prompt | derm_only | sensitivity | 0.4583333333333333 | 0.7894736842105263 | 0.001 | 5 | 4 | 4 | 4 | 0.010 |
| GPT-5.2 · effort none · revised prompt | derm_plus_clin | F1 | 0.4533333333333333 | 0.7532467532467533 | 0.000 | 4 | 3 | 2 | 3 | 0.003 |
| GPT-5.2 · effort none · revised prompt | derm_plus_clin | sensitivity | 0.3541666666666667 | 0.7631578947368421 | 0.000 | 5 | 5 | 3 | 5 | 0.001 |
| GPT-5.6 Luna · effort medium · majority of 3 | derm_only | F1 | 0.5945945945945946 | 0.7652173913043478 | 0.012 | 4 | 0 | 0 | 0 | 0.067 |
| GPT-5.6 Luna · effort medium · majority of 3 | derm_only | sensitivity | 0.6875 | 0.9583333333333334 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| GPT-5.6 Luna · effort medium · majority of 3 | derm_plus_clin | F1 | 0.6422018348623854 | 0.75 | 0.135 | 0 | 0 | 0 | 0 | 0.693 |
| GPT-5.6 Luna · effort medium · majority of 3 | derm_plus_clin | sensitivity | 0.6875 | 0.8157894736842105 | 0.156 | 0 | 0 | 0 | 0 | 0.705 |
| GPT-5.6 Luna · effort medium · rep 1 | derm_only | F1 | 0.5794392523364486 | 0.7652173913043478 | 0.009 | 3 | 0 | 0 | 0 | 0.092 |
| GPT-5.6 Luna · effort medium · rep 1 | derm_only | sensitivity | 0.6458333333333334 | 0.9375 | 0.000 | 6 | 6 | 5 | 6 | 0.000 |
| GPT-5.6 Luna · effort medium · rep 1 | derm_plus_clin | F1 | 0.6862745098039216 | 0.7547169811320755 | 0.334 | 0 | 0 | 0 | 0 | 0.915 |
| GPT-5.6 Luna · effort medium · rep 1 | derm_plus_clin | sensitivity | 0.7291666666666666 | 0.868421052631579 | 0.092 | 0 | 0 | 0 | 0 | 0.600 |
| GPT-5.6 Luna · effort medium · rep 2 | derm_only | F1 | 0.591304347826087 | 0.7652173913043478 | 0.012 | 1 | 0 | 0 | 0 | 0.116 |
| GPT-5.6 Luna · effort medium · rep 2 | derm_only | sensitivity | 0.7083333333333334 | 0.9166666666666666 | 0.006 | 4 | 0 | 0 | 0 | 0.056 |
| GPT-5.6 Luna · effort medium · rep 2 | derm_plus_clin | F1 | 0.6326530612244898 | 0.7450980392156863 | 0.124 | 0 | 0 | 0 | 0 | 0.351 |
| GPT-5.6 Luna · effort medium · rep 2 | derm_plus_clin | sensitivity | 0.6458333333333334 | 0.8421052631578947 | 0.034 | 1 | 0 | 0 | 0 | 0.344 |
| GPT-5.6 Luna · effort medium · rep 3 | derm_only | F1 | 0.6 | 0.7678571428571429 | 0.016 | 4 | 0 | 0 | 0 | 0.114 |
| GPT-5.6 Luna · effort medium · rep 3 | derm_only | sensitivity | 0.6875 | 0.9473684210526315 | 0.000 | 6 | 6 | 6 | 6 | 0.002 |
| GPT-5.6 Luna · effort medium · rep 3 | derm_plus_clin | F1 | 0.5769230769230769 | 0.7547169811320755 | 0.019 | 1 | 0 | 0 | 0 | 0.192 |
| GPT-5.6 Luna · effort medium · rep 3 | derm_plus_clin | sensitivity | 0.625 | 0.8333333333333334 | 0.019 | 1 | 0 | 0 | 0 | 0.190 |
| GPT-5.6 Luna · effort medium · revised prompt | derm_only | F1 | 0.5747126436781609 | 0.7708333333333334 | 0.010 | 1 | 0 | 0 | 0 | 0.102 |
| GPT-5.6 Luna · effort medium · revised prompt | derm_only | sensitivity | 0.5208333333333334 | 0.7708333333333334 | 0.009 | 2 | 0 | 0 | 0 | 0.089 |
| GPT-5.6 Luna · effort medium · revised prompt | derm_plus_clin | F1 | 0.5060240963855421 | 0.6923076923076923 | 0.049 | 1 | 0 | 0 | 0 | 0.265 |
| GPT-5.6 Luna · effort medium · revised prompt | derm_plus_clin | sensitivity | 0.4166666666666667 | 0.7105263157894737 | 0.005 | 2 | 1 | 0 | 2 | 0.048 |
| GPT-6 Astra · effort medium · 200 pilot + 260 new | derm_only | F1 | 0.7 | 0.7863247863247863 | 0.198 | 0 | 0 | 0 | 0 | 0.778 |
| GPT-6 Astra · effort medium · 200 pilot + 260 new | derm_only | sensitivity | 0.8958333333333334 | 0.9583333333333334 | 0.230 | 0 | 0 | 0 | 0 | 0.809 |
| GPT-6 Astra · effort medium · 200 pilot + 260 new | derm_plus_clin | F1 | 0.7422680412371134 | 0.8275862068965517 | 0.166 | 0 | 0 | 0 | 0 | 0.884 |
| GPT-6 Astra · effort medium · 200 pilot + 260 new | derm_plus_clin | sensitivity | 0.8333333333333334 | 1.0 | 0.001 | 3 | 1 | 1 | 1 | 0.006 |
| Pilot run · GPT-5.2 | derm_only | F1 | 0.358974358974359 | 0.7358490566037735 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| Pilot run · GPT-5.2 | derm_only | sensitivity | 0.2916666666666667 | 0.8125 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| Pilot run · GPT-5.2 | derm_plus_clin | F1 | 0.5287356321839081 | 0.7676767676767676 | 0.002 | 6 | 6 | 6 | 6 | 0.016 |
| Pilot run · GPT-5.2 | derm_plus_clin | sensitivity | 0.4791666666666667 | 0.868421052631579 | 0.000 | 6 | 6 | 6 | 6 | 0.002 |
| Pilot run · GPT-5.6 Luna | derm_only | F1 | 0.6071428571428571 | 0.75 | 0.045 | 1 | 0 | 0 | 0 | 0.435 |
| Pilot run · GPT-5.6 Luna | derm_only | sensitivity | 0.7083333333333334 | 0.9210526315789473 | 0.007 | 4 | 2 | 0 | 2 | 0.037 |
| Pilot run · GPT-5.6 Luna | derm_plus_clin | F1 | 0.6407766990291263 | 0.7735849056603774 | 0.061 | 0 | 0 | 0 | 0 | 0.603 |
| Pilot run · GPT-5.6 Luna | derm_plus_clin | sensitivity | 0.6875 | 0.8541666666666666 | 0.050 | 0 | 0 | 0 | 0 | 0.251 |
| Published (rebuilt from original Table 2) | derm_only | F1 | 0.4 | 0.7207207207207207 | 0.000 | 4 | 4 | 2 | 4 | 0.000 |
| Published (rebuilt from original Table 2) | derm_only | sensitivity | 0.375 | 0.8333333333333334 | 0.000 | 6 | 6 | 6 | 6 | 0.000 |
| Published (rebuilt from original Table 2) | derm_plus_clin | F1 | 0.5 | 0.693069306930693 | 0.026 | 2 | 0 | 0 | 0 | 0.166 |
| Published (rebuilt from original Table 2) | derm_plus_clin | sensitivity | 0.4583333333333333 | 0.7368421052631579 | 0.007 | 6 | 0 | 4 | 4 | 0.052 |
