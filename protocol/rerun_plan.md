# Re-run plan (v0.1, 2026-12-04)

No paid run starts until the PI approves the cost estimate. Part B also needs the revised prompt approved.
All arms use `analysis/run_models.py`, all 460 lesions, both imaging conditions (dermoscopy; dermoscopy + close-up).
Each arm writes to `analysis/runs/<run-tag>/calls.jsonl`. Re-running a command resumes it.

| Arm | Purpose | Models | Prompt | Reasoning effort | Repeats | Calls |
|---|---|---|---|---|---|---|
| A | Confirm the original result; run-to-run stability | gpt-5.2, gpt-5.6-luna, gpt-6-astra | original (verbatim) | provider default (gpt-5.2 "none"; Luna/Astra "medium"), recorded | 3 | 8,280 |
| M | Matched comparison: is GPT-5.2's gap a model effect or a reasoning-effort effect? | gpt-5.2 | original | "medium" (sent explicitly) | 1 | 920 |
| B | Prompt sensitivity: does defining "malignant" etc. change the gap? | all three | revised (pending approval) | provider default | 1 | 2,760 |

Total: 11,960 calls.

## Token projection (from the 60-call pilot)
- Input ≈ 404 tokens per call (dermoscopy) / 752 (+ close-up), the same for every model.
- Output per call:
  - gpt-5.2 (effort "none"): 16;
  - Luna: 157 / 192;
  - Astra: 85 / 69.
- Arm M output is **not measured**: GPT-5.2 at "medium" has not been called yet. Luna's figure is used as a proxy,
  so this part of the estimate is uncertain.

| Arm | Input (M tokens) | Output (M tokens) |
|---|---|---|
| A | 4.80 | 0.73 |
| M | 0.53 | ~0.16 (proxy) |
| B | 1.60 | ~0.27 (+ longer answers; diagnosis field) |
| **Total** | **~6.9** | **~1.2** |

Cost = tokens × current per-token prices (not in the repo). Fill in with `analysis/summarise_usage.py --price ...`.

## Commands (run only after approval)
```
python analysis/run_models.py --run-tag armA --models gpt-5.2 gpt-5.6-luna gpt-6-astra --repeats 3 --workers 4
python analysis/run_models.py --run-tag armM --models gpt-5.2 --reasoning-effort medium --workers 4
python analysis/run_models.py --run-tag armB --models gpt-5.2 gpt-5.6-luna gpt-6-astra --prompt revised --workers 4
```
Order: A first, then M; B after its prompt is approved. Record the calendar dates of each arm in NOTES.md.

## Analysis of the new runs
- Phase 2 metrics per run, and per lesion by majority vote over the 3 Arm-A repeats.
- Stability: per-lesion flip rate, Fleiss' κ, and whether each tone-pair class (equivalent / exceeds / inconclusive)
  changes between repeats.
- Arm M vs Arm A (gpt-5.2): paired difference in per-tone and BCC-only sensitivity.
- Arm B vs Arm A: the same, plus how often a missed BCC was still named as BCC (diagnosis field).
- The pilot and the earlier runs are kept separate and reported as pilot data.

## Cost estimate (prices read 2026-12-04 from developers.openai.com, Standard tier, USD per 1M tokens)
| Model | Input | Output | Source page notes |
|---|---|---|---|
| gpt-5.2 (`gpt-5.2-2025-12-11`) | 1.75 | 14.00 | reasoning effort: none (default) … xhigh |
| gpt-5.6-luna | 0.20 | 1.20 | "nano"-tier, cost-optimised; effort default medium |
| gpt-6-astra | 10.00 | 50.00 | effort low … max (no "none"); Batch/Flex 50% off |

| Arm | gpt-5.2 | Luna | Astra | Total |
|---|---|---|---|---|
| A (3 repeats) | $3.41 | $0.90 | $26.61 | $30.92 |
| M (gpt-5.2 medium; Luna output as proxy) | $3.18 (≤ $12.17 if 5× longer) | — | — | $3.18 |
| B (1 run; output +30% assumed) | $1.20 | $0.36 | $9.94 | $11.50 |
| **All arms** | | | | **≈ $46 (≤ ~$55)** |

The pilot itself cost about $0.22. Astra is 80% of the total. Using the Batch API for Astra would halve its cost,
but it changes how calls are made (async, 24 h window), so it is not planned.

## Budget-constrained plan (v0.2, 2026-12-04): SUPERSEDES the arms above
Available budget: $18.75. Spending cap: **$15** (≈ $3.75 kept as margin). Every command carries `--budget-usd`, so
the runner stops starting new calls once its estimated spend reaches the cap. It can overshoot only by calls already
in flight (≤ 4 calls, a few cents).

| Step | What | Calls | Est. cost | Cap |
|---|---|---|---|---|
| 1 | Arm A: gpt-5.2 + Luna, original prompt, defaults, **3 repeats**, all 460 × 2 conditions | 5,520 | $4.31 | $5.50 |
| 2 | Astra: the **260 lesions it has not seen**, original prompt, 1 run, both conditions → Astra on all 460 (combined with the earlier 200) | 520 | $5.01 | $6.00 |
| 3a | Arm M mini-pilot: gpt-5.2 at effort "medium", 10 lesions × 2 conditions, to measure its reasoning length | 20 | ~$0.07 | $0.30 |
| 3b | Arm M: full 460 × 2, **only if** 3a projects ≤ $4 | 920 | ~$3.18 | $4.00 |
| 4 | Arm B: revised prompt, gpt-5.2 + Luna only (needs prompt approval) | 1,840 | ~$1.87 | $2.50 |
| | **Total** | 8,820 | **≈ $14.4** | |

Dropped to fit the budget: repeated runs for Astra; Astra in Arm B. Astra's results stay single-run; its new 260
lesions come from a different date than the earlier 200 (a limitation to report).

```
python analysis/run_models.py --run-tag armA_52_luna --models gpt-5.2 gpt-5.6-luna --repeats 3 --budget-usd 5.5
python analysis/run_models.py --run-tag astra_rest --models gpt-6-astra --lesion-file analysis/runs/astra_remaining_260.csv --budget-usd 6
python analysis/run_models.py --run-tag armM_minipilot --models gpt-5.2 --reasoning-effort medium --lesion-file analysis/runs/armM_minipilot_lesions.csv --budget-usd 0.3
python analysis/run_models.py --run-tag armM --models gpt-5.2 --reasoning-effort medium --budget-usd 4
```
