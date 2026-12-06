# Balanced and not significant is not fair: a reanalysis of skin-tone fairness in vision-language models for skin-lesion malignancy discrimination

Yared Solomon

AI-4AI Computer Vision Group, African Institute for Artificial Intelligence (AI-4AI), North Legon, Accra, Ghana

Correspondence: Yared Solomon, Addis Ababa, Ethiopia. Email: yaredyaya16@gmail.com

Draft v0.5, 2026-12-05. Trimmed from v0.4 (kept as `paper/manuscript_v0.4_untrimmed.md`); detailed methods moved to
`paper/supplementary_methods.md`. Author-facing notes are marked **[NOTE]**. Every number comes from
`analysis/outputs/` and can be regenerated with `python analysis/run_all.py`. Tables are in `paper/tables/`.

---

## Abstract

**Background.** Skin-tone fairness of diagnostic AI is often judged by balancing images per tone group and finding
no significant difference. A recent evaluation of GPT-5.2 on a tone-balanced subset of MILK10k used this approach
and concluded that malignancy discrimination was stable across skin tones.

**Methods.** I re-ran the published zero-shot pipeline on the same 460 lesions (92 per image-estimated tone
group), with dermoscopy alone and with a clinical close-up, logging every request. GPT-5.2 and GPT-5.6 Luna were
run three times at default settings; GPT-5.2 once at "medium" reasoning effort (default "none"); GPT-6 Astra once;
and GPT-5.2 and Luna once with a revised prompt. I assessed worst-group and within-diagnosis sensitivity,
equivalence of tone-group pairs (margin 10 percentage points), power, specificity, calibration and run-to-run
agreement, and re-implemented the original study's F1 test. All analyses were exploratory.

**Results.** GPT-5.2's accuracy reproduced (0.557–0.563; published 0.559). At default settings its sensitivity was
0.79–0.82 in tone groups 1–2 and 0.25–0.38 in groups 3–5 in every run, and the gap persisted within basal cell
carcinoma and after diagnosis standardisation. Medium reasoning effort raised worst-group sensitivity by 0.35 (95%
CI 0.25 to 0.50) and lowered specificity by 0.21, with little change in AUROC. Only 3 of 80 primary tone-group
comparisons met equivalence, all for Astra, which achieved uniform sensitivity by calling 67–87% of lesions
malignant. The original study's F1 test passed GPT-5.2 at medium effort, Luna and Astra, although the same test on
sensitivity found 6 of 10 pairs significantly different for Luna with dermoscopy. Applied to the published results,
it found 4 of 10 significant F1 differences where none were reported. A revised prompt did not remove the gap, and
missed carcinomas in groups 3–5 were often named actinic keratosis.

**Conclusions.** A balanced sample and a non-significant test do not show that a model is fair. Here the verdict
also depended on an unreported inference setting and on prompt wording. I propose minimum reporting items for
skin-tone audits.

---

## 1. Introduction

Large multimodal models can now take a photograph of a skin lesion and return a diagnosis, prompting evaluations of
their use in triage [1–3]. Darker skin is under-represented in public dermatology datasets, and models can perform
worse on it [4–6], so skin-tone audits are an expected part of any evaluation.

A common audit design samples the same number of images from each tone group, compares a summary metric across
groups, and concludes that performance is stable if the difference is not significant. Frederickson, Adunyah and
Wang (2026) used this design to evaluate GPT-5.2 on 460 MILK10k lesions (92 per tone group) and concluded that
malignancy discrimination was stable across skin tones [7]. They released their code and lesion list, which made
this study possible.

The design has four known weaknesses:
1. **A non-significant test cannot show that groups are equal.** That requires an equivalence test with a
   pre-stated margin [8, 9].
2. **Balanced counts are not balanced difficulty.** Tone groups can differ in diagnosis mix.
3. **Summary metrics hide where errors fall.** Accuracy, F1 and AUROC can stay stable while sensitivity and
   specificity move in opposite directions.
4. **A single run at unreported settings is not a fixed object.** Hosted models are stochastic, and their behaviour
   depends on provider defaults, such as how much "reasoning" they do, that audits rarely record.

I re-ran GPT-5.2 and two newer models on the same lesions, with full logging and repeated runs, to ask whether the
"fair across skin tones" conclusion survives when these weaknesses are addressed. This study measures skin tone,
not race or ethnicity, which MILK10k does not record.

---

## 2. Methods

### 2.1 Data
I used the original study's 460 lesions, each with one dermoscopic image and one clinical close-up, from the ISIC
Archive (CC-BY-NC) [11, 12]. Skin tone is MILK10k's `skin_tone_class`, an image-estimated ordinal scale from 0
(darkest) to 5 (lightest); it is neither the Monk scale nor clinician-rated Fitzpatrick type. As in the original
study, class 0 (n = 6) was merged into class 1.

Groups were balanced by count but not by diagnosis (Table 1). 45 of the 55 melanomas are in groups 1–2, and BCC
rises from 20 lesions in group 1 to 37 in groups 4 and 5. 44 lesions (42 benign) were diagnosed clinically rather
than by histopathology, although the original study describes all diagnoses as histopathology-confirmed. The
original authors excluded lesions labelled indeterminate epidermal proliferations; in MILK10k all of these are
actinic keratoses, so the subset contains none. All 16 melanomas at tone class 1 in the MILK10k training set are in
the subset, so a melanoma-specific comparison for the darkest tones is not possible.

### 2.2 Models and inference
I used the authors' zero-shot prompt unchanged, which asks for a Malignant/Benign label and a confidence, sent
through the OpenAI Responses API without a system prompt, temperature or token limit. I logged request settings,
the settings returned by the API, raw responses and retries (Supplementary Methods S1). All 9,720 re-run calls
returned valid output. Runs (all on 4 December 2026; Table 4):
- **GPT-5.2** (snapshot `gpt-5.2-2025-12-11`), whose default reasoning effort is "none": three runs at default,
  one at "medium".
- **GPT-5.6 Luna** (default effort "medium"): three runs.
- **GPT-6 Astra** (default "medium"): one run, combining 200 lesions from an earlier run with 260 new ones.

Luna and Astra are identified only by alias (S2). An earlier unlogged run of my own, about
three months before, was used to check reproducibility (S3; Tables S2–S3).

**Revised prompt.** After analysing the re-runs, I tested a prompt that described the images, defined malignant
(melanoma, BCC, SCC including in-situ disease and keratoacanthoma; everything else, including actinic keratosis,
benign) and asked for a diagnosis, a label and a probability of malignancy (S4). GPT-5.2 at both effort settings
and Luna were run once (2,760 calls); Astra was not, because of cost.

For models run three times, run 1 is the primary estimate, chosen because it was first. P(malignant) was the
confidence for a Malignant call and 1 − confidence otherwise, as in the original analysis.

### 2.3 Outcomes and statistics
Ground truth was MILK10k `diagnosis_1`. By tone group I report sensitivity, specificity, positive-call rate,
AUROC and expected calibration error (ECE). The primary fairness outcome is **worst-group sensitivity**, because a
missed cancer is the costliest error in triage. To address case mix I report sensitivity within diagnosis
(BCC-only as the main comparison) and diagnosis-standardised sensitivity.

Each of the 10 tone-group pairs was classified with Newcombe hybrid-score intervals [10] at margin M = 10
percentage points (5 points secondary): *equivalent* if the 90% CI lay within ±M; *exceeds margin* if the 95% CI
lay entirely beyond ±M; *inconclusive* otherwise. For comparison I report χ² tests across groups and a
re-implementation of the original study's test, pairwise bootstrap comparisons of F1 with Benjamini–Hochberg
adjustment. Its code was not released, so the implementation rests on stated assumptions (S5); I checked it on
confusion matrices rebuilt from the published per-group recall and specificity, which reproduce the published F1
and precision. I also report minimum detectable differences (MDD), repeatability, and paired differences for
reasoning effort and prompt.

Intervals are stratified, paired percentile bootstrap (B = 2,000) or Clopper–Pearson (S6). No multiplicity
adjustment was applied. The study was not pre-registered and all analyses are exploratory; the re-runs and the
revised prompt were each designed after the preceding data had been analysed.

---

## 3. Results

### 3.1 Reproduction and variability
With dermoscopy, GPT-5.2's accuracy matched the published 0.559 in every run (0.557, 0.557, 0.563; earlier run
0.561). With the close-up it was 0.633–0.661 against 0.609 published. Overall sensitivity and specificity split
differently from the published values (0.50 and 0.61 in run 1, against 0.565 and 0.552).

Repeated runs agreed moderately (Table 4): the same label in all three runs for 84% of lesions with GPT-5.2
(Fleiss' κ 0.79 and 0.78) and 73–79% with Luna (κ 0.62–0.66), with most changes in tone group 3. This was enough to
change conclusions: for GPT-5.2 with the close-up, 5, 1 and 5 pairs exceeded the margin in the three runs.

### 3.2 A sensitivity gap behind the summary metrics
For GPT-5.2 at default settings with dermoscopy (Table 2), sensitivity by tone group was 0.79 (95% CI 0.68–0.89),
0.81 (0.71–0.92), 0.31 (0.19–0.44), 0.33 (0.21–0.46) and 0.33 (0.21–0.48), while specificity did not differ
significantly (χ² p = 0.15). With the close-up, sensitivity was 0.87, 0.79, 0.52, 0.46 and 0.48. The pattern held in
all runs (Table 4; Table S2); the model missed more cancers in the *lighter* groups.

The original paper shows the same pattern in its own Table 2 ("recall"): 0.789, 0.833, 0.396, 0.375 and 0.479 with
dermoscopy, and 0.737, 0.729, 0.500, 0.458 and 0.521 with the close-up. Its conclusion rested instead on accuracy,
F1 and Cohen's κ, and on pairwise F1 tests reported as non-significant after adjustment. I could not reproduce
that result: applied to confusion matrices rebuilt from its Table 2, my re-implementation found 4 of 10 pairs
significantly different in F1 with dermoscopy (for example, F1 0.721 in group 2 against 0.400 in group 4; adjusted
p < 0.001) and none with the close-up (Table S5). Because the original code was not released, the difference may
come from implementation details the paper does not describe.

### 3.3 The gap is not explained by diagnosis mix
Within BCC alone, GPT-5.2 (default, dermoscopy) called 19/20, 15/17, 7/30, 12/37 and 11/37 lesions malignant
(Table S1); the BCC-only gap was 0.65–0.72 across runs. SCC in groups 3–5 was also often missed (7/14, 3/10 and 2/6
called malignant). After diagnosis standardisation, sensitivity was 0.86, 0.81, 0.28, 0.48 and 0.38, a gap of 0.59
against 0.50 unadjusted (the group-4 estimate rests on a single melanoma). Six of 10 pairs exceeded the margin in
each run (Tables 3–4).

### 3.4 The verdict depended on an unreported setting
Raising GPT-5.2's reasoning effort from "none" to "medium" (dermoscopy, paired 95% CIs; Table 4):
- sensitivity rose from 0.50 to 0.80 (+0.30, 0.24 to 0.36) and specificity fell from 0.61 to 0.40 (−0.21, −0.27
  to −0.15);
- worst-group sensitivity rose from 0.31 to 0.67 (+0.35, 0.25 to 0.50);
- the gap narrowed from 0.50 to 0.27 (−0.23, −0.40 to −0.10), and the BCC-only gap from 0.72 to 0.43;
- AUROC changed little (0.631 to 0.669; +0.037, 0.001 to 0.077).

With the close-up the gap fell from 0.41 to 0.15 (−0.26, −0.43 to −0.12). Higher effort mainly moved the operating
point toward malignant calls. The disparity remained: BCC sensitivity was 17/30 in group 3 and 24/37 in group 4
against 20/20 and 16/17 in groups 1–2, the χ² test was still significant (p = 0.001), and no pair was shown
equivalent. The original study reported no reasoning setting; the default is visible only in the API's response
metadata.

### 3.5 "Not significant" did not mean "equal"
Three model–condition combinations passed a χ² test on sensitivity: GPT-5.2 at medium effort with the close-up
(p = 0.35; sensitivity 0.75–0.90, BCC 0.73–1.00), Luna with the close-up (p = 0.11–0.52 across runs; 0.73–0.87) and
Astra with dermoscopy (Section 3.6). Of their 30 pairs, 27 could not be shown equivalent. Conversely, Luna with
dermoscopy had a non-significant accuracy difference (p = 0.051) while two sensitivity pairs and four BCC pairs
exceeded the margin.

The original study's F1 test reached similar verdicts (Table S5). It found no significant F1 difference for GPT-5.2
at medium effort, Luna (every run) and Astra in either condition, and failed GPT-5.2 at default effort in every run
(5–6 of 10 pairs with dermoscopy, 1–6 with the close-up). Applied to sensitivity, the same test found 6 of 10 pairs
significant for Luna and 4 of 10 for GPT-5.2 at medium effort with dermoscopy. F1 hid these differences.

The reason is power. With 48 malignant lesions per group, the MDD at 80% power was 0.21–0.30 for GPT-5.2 and Luna
(Table 3). Showing equivalence within 10 points would need about 275 malignant lesions per group at a sensitivity of
0.80, or 155 at 0.90; within 5 points, 1,097 and 617. The subset contains 230 malignant lesions in total. Across the
four primary models and both conditions (80 comparisons), 3 met equivalence at ±10 points (all Astra with
dermoscopy), 14 exceeded the margin (11 for GPT-5.2 at default effort, 1 at medium effort, 2 for Luna) and 63 were
inconclusive. None met equivalence at ±5 points.

### 3.6 Higher sensitivity moved the disparity to false alarms
GPT-6 Astra had the highest discrimination with dermoscopy (AUROC 0.785, 95% CI 0.743–0.821; 0.116 above GPT-5.2 at
medium effort, 0.080 to 0.151). Its sensitivity was near-uniform (0.92, 0.90, 0.96, 0.96, 0.96; χ² p = 0.61), but
specificity was 0.50, 0.57, 0.23, 0.48 and 0.34 (p = 0.008), and it called 0.67 of lesions malignant in groups 1–2
and 0.87 in group 3. Benign keratinocytic lesions were mostly called malignant outside group 1 (correct benign calls
13/24, 2/8, 4/27, 4/12, 2/8). Conventional tests would pass this model, yet its errors were moved, not removed:
from missed cancers to unnecessary referrals, unevenly across groups. It was the only model with any equivalent
pair, because sensitivity near 1 narrows the intervals (MDD 0.14–0.15). Because 200 of Astra's 460 lesions came
from the unlogged earlier run, I repeated the analysis on the 260 logged lesions alone (Table S6). The pattern held:
AUROC 0.776 (0.726–0.823), sensitivity 0.87–0.97 (χ² p = 0.56), specificity 0.22–0.61 (p = 0.030), and 0.57–0.87
called malignant. The 200 earlier lesions gave the same picture (specificity p = 0.025). No pair met equivalence in
either subset, so the three equivalent pairs depend on the full sample.

### 3.7 Calibration and melanoma
All models were overconfident. Overall ECE was 0.13 and 0.10 (dermoscopy, close-up) for GPT-5.2 at default, 0.08
and 0.05 at medium effort, 0.12 and 0.07 for Luna and 0.16 and 0.14 for Astra. For GPT-5.2 at default with
dermoscopy, ECE was 0.13 and 0.04 in groups 1–2 but 0.15, 0.27 and 0.17 in groups 3–5: most overconfident where it
missed most cancers.

Only 10 melanomas fall in groups 3–5. Detection in groups 1–2 versus 3–5 was 32/45 (0.71) vs 5/10 (0.50; 95% CI
0.19–0.81) for GPT-5.2 at default with dermoscopy, 35/45 vs 2/10 with the close-up, and 41/45 vs 8/10 at medium
effort. These estimates are too imprecise for conclusions; MILK10k cannot support a melanoma-specific comparison
across skin tones.

### 3.8 A clearer prompt did not remove the gap
If the gap arose because the original prompt left "malignant" undefined, the revised prompt should reduce it
(Table 5). In five of six combinations it instead lowered sensitivity (by 0.13 to 0.37) and raised specificity (by
0.13 to 0.27). The exception was GPT-5.2 at default effort with dermoscopy: sensitivity rose from 0.50 to 0.63
(+0.12, 0.07 to 0.18) and the gap narrowed from 0.50 to 0.33 (−0.17, −0.35 to −0.03), though the χ² test remained
significant (p = 0.002). With the close-up, GPT-5.2 at medium effort fell from 0.75 to 0.31 in worst-group
sensitivity (−0.44, −0.58 to −0.31), its gap widened from 0.15 to 0.40, and BCC-only worst-group sensitivity fell
from 0.73 to 0.23; Luna's worst group fell from 0.73 to 0.42 (−0.31, −0.44 to −0.19). The worst group was always
tone group 3 or 4. AUROC changed by −0.042 to +0.014, no pair was shown equivalent, and ECE rose to 0.14–0.22.

The named diagnoses explain the misses (Table S4). Every malignant lesion named melanoma, BCC or SCC was called
malignant, and every other name led to a benign call: missed cancers were misdiagnoses. Actinic keratosis was the
main wrong name for BCC with Luna (42 of 45 missed BCCs with dermoscopy, 51 of 61 with the close-up) and GPT-5.2 at
medium effort (33 of 56 and 50 of 73), almost all in groups 3–5. For GPT-5.2 at default effort other benign names
were more common (36 vs 22, and 40 vs 32). Because the subset contains no actinic keratoses, every such name was
wrong, and because the prompt defined actinic keratosis as benign, each became a benign call. The original prompt
asked for no diagnosis, so I cannot tell whether the same confusion underlies the original gap, or how much of the
drop the actinic keratosis instruction caused.

---

## 4. Discussion

The conclusion that GPT-5.2's malignancy discrimination is stable across skin tones does not survive reanalysis. At
the settings the original study appears to have used, the model missed most cancers in three of five tone groups,
in every run and within the same diagnosis. The reasons are general: 92 lesions per group cannot detect gaps of
20–30 points; non-significance is not equivalence; accuracy and F1 can stay flat while sensitivity and specificity
diverge; and a single run at unreported settings is not a stable basis for a fairness claim. Each model illustrates
a different failure of the standard design: a large within-diagnosis gap that summary metrics did not foreground
(GPT-5.2 at default), non-significant differences not shown to be equal (GPT-5.2 at medium effort, Luna), and
uniform sensitivity bought with uneven over-calling (Astra).

**Hidden variables.** One setting, with model, prompt and images unchanged, moved worst-group sensitivity by 35
points and halved the gap while AUROC barely changed. A clearer prompt moved operating points in opposite
directions for different models; for GPT-5.2 at medium effort with the close-up, the gap went from among the
smallest in the study (0.15) to among the largest (0.40). A fairness verdict is therefore specific to the model
version, settings, prompt and date. Evaluations of hosted models should report every setting the API returns and
the full prompt, and recognise that provider defaults can change without notice.

**Why lighter tone groups fared worse.** Diagnosis does not explain it. Asking for a diagnosis suggested a specific
confusion, BCC named as actinic keratosis or another benign lesion, concentrated in groups 3–5. Factors I could
not analyse include BCC subtype, anatomical site (missing for 173 of 460 lesions), the contributing clinic or
camera, and errors in the image-estimated tone label. An image-derived tone label can stand in for lesion
appearance or acquisition context, so audits should report such disparities without attributing them to skin tone
itself.

**Box 1. Proposed minimum reporting items for skin-tone audits of diagnostic AI**
1. Sensitivity and specificity per tone group with CIs and confusion matrices, not only accuracy, F1 or AUROC.
2. Worst-group sensitivity as the headline fairness metric.
3. Diagnosis mix per tone group, with within-diagnosis or diagnosis-standardised sensitivity.
4. A pre-stated equivalence margin and an equivalence test; never infer equality from non-significance.
5. The minimum detectable difference, or the sample size needed for the margin.
6. Positive-call rate and calibration by tone group.
7. For stochastic models, repeated runs with per-lesion agreement and the range of fairness metrics.
8. Exact model version, every inference setting returned by the provider, the full prompt, and run dates.
9. How tone was labelled, and no claims about race.

**Limitations.** GPT-5.2 and Luna were run three times, other settings once, and Astra's results combine two dates (200 lesions from the unlogged earlier run); its main findings held on the 260 logged lesions alone (Table S6).
Only two effort levels were compared, for one model. The revised prompt changed several things at once and was not
run for Astra; in particular, its actinic keratosis instruction may have turned some detectable cancers into benign
calls, and an arm without it was not run because of cost. Luna and Astra lack dated snapshots. Tone was estimated
from images. Images were specialist dermoscopy and close-ups, not phone photographs. MILK10k is public, so
training-data contamination cannot be excluded. 44 lesions lacked histopathology. The analyses were exploratory,
designed sequentially, and unadjusted for multiplicity; equivalence sample sizes assume independent groups and no
true difference; and my version of the original F1 test rests on assumptions about unreported details. These bear
on the size and cause of the disparities, not on the central methodological point.

**Conclusion.** A balanced sample and a non-significant test are not evidence that a model is fair. Here they hid a
large, reproducible sensitivity gap in one model, inconclusive comparisons in others, and uneven over-calling in a
third, and the gap depended on an unreported setting and on prompt wording. Skin-tone audits should report
worst-group sensitivity, control for diagnosis, test equivalence against a stated margin, report power, repeat
runs and record every inference setting and the prompt.

---

## Data and code availability
Analysis code, per-lesion model outputs (full request/response logs for the December 2026 runs; outputs only for
the earlier unlogged run) and all tables: https://github.com/yared321/vlm-skin-tone-fairness-audit
(currently private; to be made public on submission). One command
(`python analysis/run_all.py`) regenerates every table and figure from the model outputs in the repository. The original inference pipeline and
lesion list are from github.com/qwangmsk/Melanoma-Detect. MILK10k images are available from the ISIC Archive
under CC-BY-NC.

## Acknowledgements
I thank Frederickson, Adunyah and Wang for releasing their code and lesion list; the original inference pipeline
is theirs. I thank Dr Uche Onyekpe for his guidance as advisor and for reviewing and commenting on the manuscript.

## Use of AI tools
The GPT models evaluated here are the objects of study, not tools used to write the paper. Separately, an AI
assistant (Claude, Anthropic; used through Claude Code and claude.ai, November–December 2026) was used under the
author's direction to write and run the analysis code, prepare the API runs, check references against PubMed and
Crossref, and draft and edit the manuscript text. The assistant also reviewed the repository and manuscript. All
analyses were specified, checked and approved by the author. Every reported number is regenerated by the released
code from the model outputs in the repository, and the author takes full responsibility for the content. The
assistant is not an author. [NOTE: confirm claude.ai was used and that use began in November; the repository log
starts on 4 December 2026.]

## Funding
This research received no specific funding. The author is an unpaid research fellow of the African Institute for
Artificial Intelligence (AI-4AI). API costs for the December 2026 model runs (US$18.75) were [paid by the author /
covered by …]. [NOTE: confirm "unpaid"; state who paid; the cost of the earlier pilot run is not recorded.]

## Competing interests
The author declares no competing interests.

## Ethics
This study used only publicly available images and metadata from the MILK10k dataset (ISIC Archive, CC-BY-NC). No
patients were recruited and no identifiable information was accessed, so ethics approval was not required. Images
were sent to the OpenAI API for inference, for non-commercial research in line with the dataset's licence, as in the
original study. [NOTE: check the target journal's policy; some ask for an explicit statement from an ethics committee
or institution. Add "de-identified" only with a citation to the ISIC/MILK10k description.]

## Author contributions
Y.S.: conceptualisation, methodology, software, formal analysis, investigation, data curation, visualisation,
writing – original draft, writing – review and editing.

## References
Refs 1–6 and 8–10 verified against PubMed (NCBI E-utilities) and Crossref, and refs 11–12 against the ISIC Archive
page and Crossref, on 2026-12-05. Ref 7 was checked against the published PDF.

1. Shifai N, van Doorn R, Malvehy J, Sangers TE. Can ChatGPT vision diagnose melanoma? An exploratory diagnostic
   accuracy study. J Am Acad Dermatol. 2024;90(5):1057–1059. doi:10.1016/j.jaad.2023.12.062. PMID 38244612.
2. Sattler SS, Chetla N, Chen M, Hage TR, Chang J, Guo WY, Hugh J. Evaluating the diagnostic accuracy of ChatGPT-4
   Omni and ChatGPT-4 Turbo in identifying melanoma: comparative study. JMIR Dermatol. 2025;8:e67551.
   doi:10.2196/67551. PMID 40117499.
3. Wang Q, Amugo I, Rajakaruna H, Irudayam MJ, Xie H, Shanker A, Adunyah SE. Evaluating GPT-5 for melanoma
   detection using dermoscopic images. Diagnostics (Basel). 2025;15(23):3052. doi:10.3390/diagnostics15233052.
   PMID 41374433.
4. Adamson AS, Smith A. Machine learning and health care disparities in dermatology. JAMA Dermatol.
   2018;154(11):1247–1248. doi:10.1001/jamadermatol.2018.2348. PMID 30073260.
5. Wen D, Khan SM, Ji Xu A, Ibrahim H, Smith L, Caballero J, et al. Characteristics of publicly available skin
   cancer image datasets: a systematic review. Lancet Digit Health. 2022;4(1):e64–e74.
   doi:10.1016/S2589-7500(21)00252-1. PMID 34772649.
6. Daneshjou R, Vodrahalli K, Novoa RA, Jenkins M, Liang W, Rotemberg V, et al. Disparities in dermatology AI
   performance on a diverse, curated clinical image set. Sci Adv. 2022;8(32):eabq6147. doi:10.1126/sciadv.abq6147.
   PMID 35960806.
7. Frederickson KL, Adunyah SE, Wang Q. Evaluation of GPT-5.2 for melanoma detection across skin tones. Front
   Med (Lausanne). 2026;13:1816102. doi:10.3389/fmed.2026.1816102.
8. Schuirmann DJ. A comparison of the two one-sided tests procedure and the power approach for assessing the
   equivalence of average bioavailability. J Pharmacokinet Biopharm. 1987;15(6):657–680. doi:10.1007/BF01068419.
   PMID 3450848.
9. Lakens D. Equivalence tests: a practical primer for t tests, correlations, and meta-analyses. Soc Psychol
   Personal Sci. 2017;8(4):355–362. doi:10.1177/1948550617697177. PMID 28736600.
10. Newcombe RG. Interval estimation for the difference between independent proportions: comparison of eleven
    methods. Stat Med. 1998;17(8):873–890. PMID 9595617. (Erratum: Stat Med. 1999;18(10):1293.)
11. MILK study team. MILK10k [dataset]. ISIC Archive. doi:10.34970/648456. Licence CC-BY-NC.
    [NOTE: the ISIC page gives no "How to cite" text or year; format this per the journal's style for datasets]
12. Tschandl P, Akay BN, Rosendahl C, Rotemberg V, Todorovska V, Weber J, Wolber AK, Müller C, Kurtansky N,
    Halpern A, Weninger W, Kittler H. MILK10k: a hierarchical multimodal imaging-learning toolkit for diagnosing
    pigmented and nonpigmented skin cancer and its simulators. J Invest Dermatol. 2026;146(2):357–364.e7.
    doi:10.1016/j.jid.2025.06.1594.

## Figures (`paper/figures/`, PNG 300 dpi + PDF; generated by `analysis/figures.py`)
- **Figure 1** (`fig1_sens_spec_by_tone`). Sensitivity and specificity by tone group with 95% CIs, for each model
  and imaging condition.
- **Figure 2** (`fig2_gpt52_case_mix_and_effort`). GPT-5.2, dermoscopy: crude, BCC-only and
  diagnosis-standardised sensitivity by tone group, at default and medium reasoning effort.
- **Figure 3** (`fig3_pairwise_equivalence`). All tone-group pairwise differences in sensitivity with Newcombe 90%
  CIs against ±10 and ±5 point equivalence bands, coloured by classification.
- **Figure 4** (`fig4_repeat_runs`). Per-tone sensitivity in the three repeated runs (GPT-5.2 and Luna).
- **Figure 5** (`fig5_power`). Minimum detectable difference and required sample size against sensitivity, with
  this study's per-group sample size marked.

## Tables
- Table 1 — `paper/tables/table1_cohort.md`
- Table 2 — `paper/tables/table2_per_tone.md`
- Table 3 — `paper/tables/table3_fairness_tests.md`
- Table 4 — `paper/tables/table4_repeats_effort.md`
- Table 5 — `paper/tables/table5_revised_prompt.md`
- Table S1 — `paper/tables/tableS1_by_diagnosis.md`
- Supplementary Methods — `paper/supplementary_methods.md`
- Table S5 (original study's test, re-implemented) — `paper/tables/tableS5_original_test.md`
- Tables S2–S3 (earlier run) — `paper/tables/tableS2_pilot_per_tone.md`, `paper/tables/tableS3_pilot_fairness_tests.md`
- Table S4 (revised prompt, diagnoses named) — `paper/tables/tableS4_revised_named_dx.md`
- Table S6 (GPT-6 Astra, logged lesions only) — `paper/tables/tableS6_astra_logged.md`
