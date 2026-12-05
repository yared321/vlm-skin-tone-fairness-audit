# VLM skin-tone fairness audit

Reanalysis of skin-tone fairness of vision-language models (VLMs) for skin-lesion **malignancy discrimination** on
the MILK10k dataset.

The manuscript is *Balanced and not significant is not fair: a reanalysis of skin-tone fairness in vision-language
models for skin-lesion malignancy discrimination* (Yared Solomon, AI-4AI Computer Vision Group, African Institute
for Artificial Intelligence). The draft is in [`paper/manuscript.md`](paper/manuscript.md).

## What this is

Frederickson, Adunyah & Wang (2026) evaluated GPT-5.2 on a tone-balanced subset of 460 MILK10k lesions and
concluded that its performance was stable across skin tones ([Front. Med. 13:1816102](https://doi.org/10.3389/fmed.2026.1816102)).
This repository re-runs their zero-shot pipeline on the same lesions, with full logging and repeated runs, and
re-examines that conclusion. It covers:
- GPT-5.2 (3 runs at default settings, 1 at "medium" reasoning effort);
- GPT-5.6 Luna (3 runs) and GPT-6 Astra (1 run);
- a revised prompt (GPT-5.2 at both effort settings, and Luna);
- worst-group and within-diagnosis sensitivity, equivalence testing, power, calibration and run-to-run agreement;
- a re-implementation of the original study's pairwise F1 test.

The study measures skin tone (MILK10k's image-estimated `skin_tone_class`), not race or ethnicity.

## Reproduce every table and figure

```bash
pip install -r requirements.txt
python analysis/run_all.py
```

This needs no API key and no images. It reads the logged model outputs in `analysis/runs/` and the pilot outputs in
`assessment-on-milk10k/`. It writes `analysis/outputs/`, `paper/tables/` and `paper/figures/`. All randomness is
seeded.

## Repository layout

| Path | Contents |
|---|---|
| `analysis/` | Runner (`run_models.py`), analysis scripts, `run_all.py`, logged runs (`runs/`) and outputs |
| `paper/` | Manuscript, supplementary methods, tables and figures |
| `protocol/` | Design notes, including the revised-prompt draft |
| `assessment-on-milk10k/` | Outputs of the earlier pilot run by AI-4AI Computer Vision Group 2, and the original authors' 460-lesion ID list |
| `NOTES.md` | Running research log |
| `*.csv`, `build_milk10k_metadata.py`, `download_milk10k_460.py` | MILK10k metadata, lesion lists, and download/metadata scripts |

## Making new model runs (optional, paid API)

`analysis/run_models.py` calls the OpenAI API. It needs:
- an `.env` file in the repository root with `OPENAI_API_KEY=...` (never commit it);
- the MILK10k images in `milk10k_images/` (`python download_milk10k_460.py`);
- the original authors' script at `assessment-on-milk10k/milk10k_malignancy_eval.py`, copied from
  [qwangmsk/Melanoma-Detect](https://github.com/qwangmsk/Melanoma-Detect). The runner checks that its prompt matches
  that script word for word before any call. The script is not included here because the original repository has
  no licence.

## Credit

- **Original pipeline, prompt and lesion list:** Frederickson, Adunyah and Wang,
  [qwangmsk/Melanoma-Detect](https://github.com/qwangmsk/Melanoma-Detect). Their 460-lesion ID list
  (`assessment-on-milk10k/milk10k-460-image-ids.csv`) is included for reproducibility.
- **Earlier pilot run:** AI-4AI Computer Vision Group 2.
- **Reanalysis, re-runs and manuscript:** Yared Solomon.
- **Data:** MILK10k, ISIC Archive, [doi:10.34970/648456](https://doi.org/10.34970/648456), licence CC-BY-NC.
  Described in Tschandl et al., J Invest Dermatol 2026;146(2):357–364.e7,
  [doi:10.1016/j.jid.2025.06.1594](https://doi.org/10.1016/j.jid.2025.06.1594). Images are not included and must be
  downloaded from the ISIC Archive.

## Licence

Not yet chosen. Until a licence is added, all rights are reserved. The MILK10k metadata files remain under the
dataset's CC-BY-NC licence.
