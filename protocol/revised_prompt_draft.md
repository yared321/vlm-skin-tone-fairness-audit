# Revised prompt (Part B): DRAFT for PI review, not yet used in any run

Part B is a separate, clearly labelled condition. Part A keeps the authors' original prompt unchanged.

## What changes, and why

| Change | Reason |
|---|---|
| Define "malignant": melanoma (incl. in situ), BCC, SCC (incl. in situ / Bowen's, keratoacanthoma) | The original prompt never defines it. GPT-5.2 missed many BCCs; this tests whether that is a definition problem. |
| Ask for `p_malignant` (probability) instead of "confidence" | Gives a proper score for AUROC and calibration, instead of confidence in a label converted afterwards. |
| Ask for `diagnosis` (most likely specific diagnosis) | Shows whether a missed BCC was recognised as BCC; allows a melanoma-specific analysis. |
| Label the images | The model knows which image is the dermoscopy and which the close-up. |
| Structured output (JSON schema, strict) | Removes parse failures. Response text still logged. |
| Not added: skin tone, age, sex, body site, history | Would change the question. Image-only, as in the original. |

## Prompt text

**Dermoscopy only**
```
You are assessing a skin lesion from one dermoscopic image.

Classify the lesion as Malignant or Benign.
Malignant means: melanoma (including melanoma in situ), basal cell carcinoma, or squamous cell carcinoma
(including squamous cell carcinoma in situ / Bowen's disease and keratoacanthoma).
Everything else is Benign.

Return JSON with:
  diagnosis: the single most likely specific diagnosis
  pred: "Malignant" or "Benign"
  p_malignant: your probability (0 to 1) that the lesion is malignant
```

**Dermoscopy + clinical close-up**
Same text, with the first line replaced by
`You are assessing a skin lesion from two images of the same lesion: Image 1 is dermoscopic, Image 2 is a clinical close-up.`
In the request, the image labels go immediately before each image ("Image 1 (dermoscopic):", "Image 2 (clinical close-up):").

## Questions for the PI
1. Should actinic keratosis be named as Benign explicitly? (MILK10k labels it benign; it is absent from this subset.)
2. Keep `pred` and `p_malignant` both? (They can disagree. We would use `pred` for sensitivity/specificity and
   `p_malignant` for AUROC/calibration, and report how often they disagree.)
3. Reasoning effort for Part B: provider default (as Part A), or fixed and recorded?
