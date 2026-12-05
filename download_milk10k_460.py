#!/usr/bin/env python3
"""
Download the 460-lesion / 920-image Milk10K subset used in
Frederickson et al. 2026 (GPT-5.2 melanoma / skin-tone study).

Reads milk10k-460-image-ids.csv (columns: lesion_id, image_type, isic_id)
-- the file published at https://github.com/qwangmsk/Melanoma-Detect/blob/main/assessment-on-milk10k/milk10k-460-image-ids.csv --
and downloads each image directly from the ISIC Archive's public S3
storage via the ISIC API v2 (no login/API key required -- Milk10K
images are public, CC-BY-NC licensed). Also saves the per-image
diagnosis metadata the API returns alongside each image.

Usage:
    python download_milk10k_460.py \
        --ids milk10k-460-image-ids.csv \
        --out milk10k_images \
        --meta-out milk10k_images_metadata.csv
"""
import argparse
import csv
import json
import time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError

API_BASE = "https://api.isic-archive.com/api/v2/images/{}/"
UA = {"User-Agent": "milk10k-subset-downloader/1.0"}


def fetch_json(isic_id, retries=3, backoff=2.0):
    url = API_BASE.format(isic_id)
    for attempt in range(1, retries + 1):
        try:
            req = Request(url, headers=UA)
            with urlopen(req, timeout=30) as resp:
                return json.loads(resp.read())
        except (HTTPError, URLError):
            if attempt == retries:
                raise
            time.sleep(backoff * attempt)


def download_file(url, dest, retries=3, backoff=2.0):
    for attempt in range(1, retries + 1):
        try:
            req = Request(url, headers=UA)
            with urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
                f.write(resp.read())
            return
        except (HTTPError, URLError):
            if attempt == retries:
                raise
            time.sleep(backoff * attempt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True, help="Path to milk10k-460-image-ids.csv")
    ap.add_argument("--out", default="milk10k_images", help="Output image directory")
    ap.add_argument("--meta-out", default="milk10k_images_metadata.csv",
                     help="Where to write collected per-image metadata")
    ap.add_argument("--sleep", type=float, default=0.25,
                     help="Seconds to sleep between requests (be polite to the API)")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(args.ids, newline="") as f:
        rows = list(csv.DictReader(f))
    print(f"{len(rows)} images to fetch")

    meta_rows = []
    failures = []
    for i, row in enumerate(rows, 1):
        isic_id = row["isic_id"]
        lesion_id = row["lesion_id"]
        image_type = row["image_type"]
        type_slug = "clinical" if "clinical" in image_type else "dermoscopic"
        dest = out_dir / f"{lesion_id}_{type_slug}_{isic_id}.jpg"

        if dest.exists():
            print(f"[{i}/{len(rows)}] {isic_id} already downloaded, skipping")
            continue

        try:
            info = fetch_json(isic_id)
            img_url = info["files"]["full"]["url"]
            download_file(img_url, dest)

            clinical = info.get("metadata", {}).get("clinical", {})
            meta_rows.append({
                "lesion_id": lesion_id,
                "isic_id": isic_id,
                "image_type": image_type,
                "diagnosis_1": clinical.get("diagnosis_1", ""),
                "diagnosis_2": clinical.get("diagnosis_2", ""),
                "diagnosis_3": clinical.get("diagnosis_3", ""),
                "diagnosis_confirm_type": clinical.get("diagnosis_confirm_type", ""),
            })
            print(f"[{i}/{len(rows)}] downloaded {isic_id} -> {dest.name}")
        except Exception as e:
            print(f"[{i}/{len(rows)}] FAILED {isic_id}: {e}")
            failures.append(isic_id)

        time.sleep(args.sleep)

    if meta_rows:
        with open(args.meta_out, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(meta_rows[0].keys()))
            writer.writeheader()
            writer.writerows(meta_rows)
        print(f"\nWrote metadata for {len(meta_rows)} images to {args.meta_out}")

    if failures:
        print(f"\n{len(failures)} images failed, re-run the script to retry "
              f"(already-downloaded files are skipped): {failures}")


if __name__ == "__main__":
    main()