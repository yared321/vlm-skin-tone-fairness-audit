#!/usr/bin/env python3
"""
Build the metadata file needed by milk10k_malignancy_eval.py /
milk10k_top3_eval.py for the 460-lesion Milk10K subset.

Combines:
  - milk10k.csv           (main metadata: diagnosis_1/2/3, etc.)
  - training_input.csv    (supplemental: skin_tone_class, i.e. MST)
  - milk10k-460-image-ids.csv  (the 460-lesion / 920-image subset list)

Download the first two from the MILK10k dataset page (no login needed):
  https://isic-archive.s3.amazonaws.com/dois/10.34970-648456/milk10k.csv
  https://isic-archive.s3.amazonaws.com/dois/10.34970-648456/supplements/training_input.csv

Get the third from the study repo:
  https://raw.githubusercontent.com/qwangmsk/Melanoma-Detect/main/assessment-on-milk10k/milk10k-460-image-ids.csv

Usage:
    python build_milk10k_metadata.py \
        --main milk10k.csv \
        --skin-tone training_input.csv \
        --subset milk10k-460-image-ids.csv \
        --out milk10k_460_metadata.csv
"""
import argparse
import csv


def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main", required=True, help="milk10k.csv")
    ap.add_argument("--skin-tone", required=True, help="training_input.csv")
    ap.add_argument("--subset", required=True, help="milk10k-460-image-ids.csv")
    ap.add_argument("--out", default="milk10k_460_metadata.csv")
    args = ap.parse_args()

    main_rows = load_csv(args.main)
    skin_rows = load_csv(args.skin_tone)
    subset_rows = load_csv(args.subset)

    main_by_id = {r["isic_id"]: r for r in main_rows}
    skin_by_id = {r["isic_id"]: r for r in skin_rows}

    out_rows = []
    missing = []
    for r in subset_rows:
        isic_id = r["isic_id"]
        m = main_by_id.get(isic_id)
        s = skin_by_id.get(isic_id)
        if not m or not s:
            missing.append(isic_id)
            continue

        # Merge MST 0 into 1, per the paper's methods (class 0 had n=6, too small)
        raw_tone = s.get("skin_tone_class", "")
        try:
            tone = int(raw_tone)
            if tone == 0:
                tone = 1
        except ValueError:
            tone = raw_tone

        out_rows.append({
            "lesion_id": r["lesion_id"],
            "isic_id": isic_id,
            "image_type": r["image_type"],
            "diagnosis_1": m.get("diagnosis_1", ""),
            "diagnosis_2": m.get("diagnosis_2", ""),
            "diagnosis_3": m.get("diagnosis_3", ""),
            "diagnosis_confirm_type": m.get("diagnosis_confirm_type", ""),
            "skin_tone_class": tone,
        })

    with open(args.out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"Wrote {len(out_rows)} rows to {args.out}")
    if missing:
        print(f"WARNING: {len(missing)} isic_ids from the subset file had no "
              f"match in the metadata files: {missing}")


if __name__ == "__main__":
    main()