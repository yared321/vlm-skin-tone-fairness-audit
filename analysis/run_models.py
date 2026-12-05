#!/usr/bin/env python3
"""
Group 2 model runner for the MILK10k skin-tone audit. The original authors' scripts are left untouched.

Every API call is logged to a JSONL file, one record per lesion x model x condition x prompt x repeat:
  - request: model requested, condition, prompt id and text hash, the exact settings sent
  - response: raw text of EVERY attempt, response id, model snapshot returned, full response metadata
    (temperature, top_p, reasoning, service tier ... as echoed by the API), token usage incl. reasoning tokens
  - timing, retries, errors, parse status, parsed label and confidence

Prompt "original" is the authors' prompt, verbatim. At start-up it is checked against the text in
assessment-on-milk10k/milk10k_malignancy_eval.py, and the run stops if they differ. The request layout also
matches theirs: one user message, text first, then the dermoscopic image, then the close-up, base64 data URLs,
no system prompt, no other parameters unless given with --reasoning-effort.

Parsing matches the authors' behaviour plus tolerance: strip code fences, take the first {...} object,
normalise the label case-insensitively. A response that cannot be parsed is retried (as in the original),
up to --max-retries attempts; then it is recorded as missing. Nothing is dropped silently.

Usage
  python analysis/run_models.py --models gpt-5.2 --conditions derm_only derm_plus_clin \
      --lesion-file analysis/runs/pilot_lesions.csv --run-tag pilot --dry-run
Re-running the same command resumes: calls already completed with status "ok" are skipped.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "milk10k_460_metadata.csv"
IMAGES = ROOT / "milk10k_images"
AUTHORS_SCRIPT = ROOT / "assessment-on-milk10k" / "milk10k_malignancy_eval.py"
RUNS = ROOT / "analysis" / "runs"

# USD per 1M tokens (input, output), Standard tier, read 2026-12-04 from developers.openai.com model pages.
# Used only for the --budget-usd guard and for logging the estimated cost of each call.
PRICES = {"gpt-5.2": (1.75, 14.00), "gpt-5.6-luna": (0.20, 1.20), "gpt-6-astra": (10.00, 50.00)}


class Budget:
    """Thread-safe spend tracker. Once spend reaches the cap, no new attempt is started."""
    def __init__(self, cap):
        self.cap, self.spent, self.lock = cap, 0.0, threading.Lock()

    def add(self, model, usage):
        if not usage:
            return 0.0
        pin, pout = PRICES.get(model, (float("nan"), float("nan")))
        c = (usage.get("input_tokens", 0) * pin + usage.get("output_tokens", 0) * pout) / 1e6
        with self.lock:
            self.spent += c
        return c

    def exhausted(self):
        return self.cap is not None and self.spent >= self.cap

PROMPTS = {
    "original": {
        "derm_only": (
            "Task: classify the lesion as Malignant or Benign based on this dermoscopic image.\n"
            "Return ONLY valid JSON with keys:\n"
            "  pred: 'Malignant' or 'Benign'\n"
            "  confidence: number from 0 to 1\n"
            "No extra keys. No prose."
        ),
        "derm_plus_clin": (
            "Task: classify the lesion as Malignant or Benign based on this dermoscopic image and the clinical close-up.\n"
            "Return ONLY valid JSON with keys:\n"
            "  pred: 'Malignant' or 'Benign'\n"
            "  confidence: number from 0 to 1\n"
            "No extra keys. No prose."
        ),
    },
}

# Revised prompt (Arm B). Approved by the PI 2026-12-04 with: actinic keratosis named Benign; both pred and
# p_malignant returned; run at default effort (both models) and at medium effort (gpt-5.2). See
# protocol/revised_prompt_draft.md. Output is constrained by a strict JSON schema (REVISED_SCHEMA).
_REV_BODY = (
    "Classify the lesion as Malignant or Benign.\n"
    "Malignant means: melanoma (including melanoma in situ), basal cell carcinoma, or squamous cell carcinoma\n"
    "(including squamous cell carcinoma in situ / Bowen's disease and keratoacanthoma).\n"
    "Everything else, including actinic keratosis, is Benign.\n"
    "\n"
    "Return JSON with:\n"
    "  diagnosis: the single most likely specific diagnosis\n"
    "  pred: \"Malignant\" or \"Benign\"\n"
    "  p_malignant: your probability (0 to 1) that the lesion is malignant"
)
PROMPTS["revised"] = {
    "derm_only": "You are assessing a skin lesion from one dermoscopic image.\n\n" + _REV_BODY,
    "derm_plus_clin": ("You are assessing a skin lesion from two images of the same lesion: Image 1 is dermoscopic, "
                       "Image 2 is a clinical close-up.\n\n" + _REV_BODY),
}
IMAGE_LABELS = {"revised": {"derm_plus_clin": ["Image 1 (dermoscopic):", "Image 2 (clinical close-up):"]}}
REVISED_SCHEMA = {
    "type": "json_schema", "name": "lesion_assessment", "strict": True,
    "schema": {"type": "object", "additionalProperties": False,
               "required": ["diagnosis", "pred", "p_malignant"],
               "properties": {"diagnosis": {"type": "string"},
                              "pred": {"type": "string", "enum": ["Malignant", "Benign"]},
                              "p_malignant": {"type": "number"}}},
}


def authors_prompts() -> dict:
    """Extract the return strings of build_prompt / build_prompt2 from the authors' script without importing it."""
    tree = ast.parse(AUTHORS_SCRIPT.read_text())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in ("build_prompt", "build_prompt2"):
            ret = next(n for n in ast.walk(node) if isinstance(n, ast.Return))
            out[node.name] = ast.literal_eval(ret.value)
    return {"derm_only": out["build_prompt"], "derm_plus_clin": out["build_prompt2"]}


def check_original_prompt():
    theirs = authors_prompts()
    for cond, text in PROMPTS["original"].items():
        if theirs[cond] != text:
            raise SystemExit(f"Original prompt for {cond} differs from the authors' script — refusing to run.")


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:12]


# ------------------------------------------------------------------------------------------------
def lesion_table() -> pd.DataFrame:
    m = pd.read_csv(META)
    derm = m[m.image_type == "dermoscopic"].set_index("lesion_id")
    clin = m[m.image_type.str.contains("clinical")].set_index("lesion_id")
    t = derm[["isic_id", "diagnosis_1", "diagnosis_2", "diagnosis_3", "skin_tone_class"]].rename(
        columns={"isic_id": "isic_id_derm"})
    t["isic_id_clin"] = clin.loc[t.index, "isic_id"]
    return t


def image_path(lesion_id: str, isic_id: str, kind: str) -> Path:
    p = IMAGES / f"{lesion_id}_{kind}_{isic_id}.jpg"
    if not p.exists():
        raise FileNotFoundError(p)
    return p


def data_url(p: Path) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()


def build_input(lesion: pd.Series, lesion_id: str, condition: str, prompt_id: str):
    text = PROMPTS[prompt_id][condition]
    content = [{"type": "input_text", "text": text}]
    paths = [image_path(lesion_id, lesion.isic_id_derm, "dermoscopic")]
    if condition == "derm_plus_clin":
        paths.append(image_path(lesion_id, lesion.isic_id_clin, "clinical"))
    labels = IMAGE_LABELS.get(prompt_id, {}).get(condition)
    for i, p in enumerate(paths):
        if labels:
            content.append({"type": "input_text", "text": labels[i]})
        content.append({"type": "input_image", "image_url": data_url(p)})
    return [{"role": "user", "content": content}], text, [p.name for p in paths]


# ------------------------------------------------------------------------------------------------
def parse(text: str, prompt_id: str = "original"):
    """Return (pred, confidence, status, extra). Original prompt: confidence in the stated label.
    Revised prompt: confidence = p_malignant (a probability of malignancy); extra holds diagnosis."""
    if text is None:
        return None, None, "empty"
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
    try:
        obj = json.loads(s)
    except Exception:
        m = re.search(r"\{.*\}", s, flags=re.DOTALL)
        if not m:
            return None, None, "no_json", {}
        try:
            obj = json.loads(m.group(0))
        except Exception:
            return None, None, "bad_json", {}
    if not isinstance(obj, dict):
        return None, None, "bad_json", {}
    pred = str(obj.get("pred", "")).strip().capitalize()
    key = "p_malignant" if prompt_id == "revised" else "confidence"
    extra = {"diagnosis": obj.get("diagnosis")} if prompt_id == "revised" else {}
    try:
        conf = float(obj.get(key))
    except Exception:
        conf = None
    if pred not in ("Malignant", "Benign"):
        return None, conf, "bad_label", extra
    if conf is None or not (0 <= conf <= 1):
        return pred, conf, "bad_confidence", extra
    return pred, conf, "ok", extra


def call_once(client, model, inp, settings, prompt_id="original"):
    kwargs = {"model": model, "input": inp}
    if prompt_id == "revised":
        kwargs["text"] = {"format": REVISED_SCHEMA}
    if settings.get("reasoning_effort"):
        kwargs["reasoning"] = {"effort": settings["reasoning_effort"]}
    t0 = time.time()
    resp = client.responses.create(**kwargs)
    dump = resp.model_dump(mode="json")
    dump.pop("output", None)  # keep metadata; the text is stored separately
    return resp.output_text, dump, time.time() - t0


def run_job(client, job, settings, max_retries, dry_run, budget):
    lesion, lid, model, cond, prompt_id, rep = job
    inp, text, files = build_input(lesion, lid, cond, prompt_id)
    rec = {
        "lesion_id": lid, "model_requested": model, "condition": cond, "prompt_id": prompt_id,
        "prompt_sha": sha(text), "repeat": rep, "image_files": files,
        "settings_sent": {k: v for k, v in settings.items() if v is not None},
        "output_format": REVISED_SCHEMA if prompt_id == "revised" else None,
        "skin_tone_class": int(lesion.skin_tone_class), "diagnosis_1": lesion.diagnosis_1,
        "started_utc": datetime.now(timezone.utc).isoformat(), "attempts": [],
    }
    if dry_run:
        rec.update(status="dry_run", payload_bytes=len(json.dumps(inp)))
        return rec
    for attempt in range(1, max_retries + 1):
        if budget.exhausted():
            rec.update(status="skipped_budget")
            return rec
        a = {"attempt": attempt}
        try:
            out_text, meta, latency = call_once(client, model, inp, settings, prompt_id)
            a["est_cost_usd"] = budget.add(model, meta.get("usage"))
            pred, conf, pstat, extra = parse(out_text, prompt_id)
            a.update(raw_text=out_text, parse_status=pstat, latency_s=round(latency, 2), response=meta)
            rec["attempts"].append(a)
            if pstat == "ok":
                rec.update(status="ok", pred=pred, confidence=conf, **extra, response_id=meta.get("id"),
                           model_returned=meta.get("model"), usage=meta.get("usage"))
                break
        except Exception as e:  # API / network error
            a.update(error=f"{type(e).__name__}: {e}")
            rec["attempts"].append(a)
        time.sleep(0.8 * attempt)  # same back-off as the authors' script
    else:
        rec["status"] = "missing"
    rec["finished_utc"] = datetime.now(timezone.utc).isoformat()
    return rec


# ------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models", nargs="+", required=True)
    ap.add_argument("--conditions", nargs="+", default=["derm_only", "derm_plus_clin"],
                    choices=["derm_only", "derm_plus_clin"])
    ap.add_argument("--prompt", default="original", choices=sorted(PROMPTS))
    ap.add_argument("--lesion-file", type=Path, help="CSV with a lesion_id column (default: all 460)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--run-tag", required=True, help="output goes to analysis/runs/<run-tag>/calls.jsonl")
    ap.add_argument("--reasoning-effort", default=None, help="omit to use (and record) the provider default")
    ap.add_argument("--max-retries", type=int, default=3)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261204, help="seed for per-repeat lesion order shuffling")
    ap.add_argument("--dry-run", action="store_true", help="build every request, call nothing")
    ap.add_argument("--budget-usd", type=float, default=None,
                    help="hard cap on estimated spend for this invocation; remaining calls are skipped "
                         "(status skipped_budget) and can be resumed later")
    args = ap.parse_args()

    check_original_prompt()
    lesions = lesion_table()
    ids = list(lesions.index)
    if args.lesion_file:
        ids = pd.read_csv(args.lesion_file).lesion_id.astype(str).tolist()
        missing = set(ids) - set(lesions.index)
        if missing:
            raise SystemExit(f"Unknown lesion ids: {sorted(missing)[:5]}")

    out_dir = RUNS / args.run_tag
    out_dir.mkdir(parents=True, exist_ok=True)
    log = out_dir / ("dry_run.jsonl" if args.dry_run else "calls.jsonl")
    done = set()
    if log.exists() and not args.dry_run:
        for line in log.read_text().splitlines():
            r = json.loads(line)
            if r.get("status") == "ok":
                done.add((r["lesion_id"], r["model_requested"], r["condition"], r["prompt_id"], r["repeat"]))

    settings = {"reasoning_effort": args.reasoning_effort}
    jobs = []
    for rep in range(1, args.repeats + 1):
        order = ids[:]
        random.Random(args.seed + rep).shuffle(order)
        for model in args.models:
            for cond in args.conditions:
                for lid in order:
                    if (lid, model, cond, args.prompt, rep) not in done:
                        jobs.append((lesions.loc[lid], lid, model, cond, args.prompt, rep))

    manifest = {"run_tag": args.run_tag, "created_utc": datetime.now(timezone.utc).isoformat(),
                "args": {k: str(v) for k, v in vars(args).items()}, "n_lesions": len(ids),
                "n_jobs_pending": len(jobs), "n_already_done": len(done),
                "prompt_sha": {c: sha(t) for c, t in PROMPTS[args.prompt].items()},
                "prompt_text": PROMPTS[args.prompt], "image_labels": IMAGE_LABELS.get(args.prompt)}
    try:
        import openai
        manifest["openai_sdk"] = openai.__version__
    except Exception:
        pass
    (out_dir / ("manifest_dry_run.json" if args.dry_run else "manifest.json")).write_text(json.dumps(manifest, indent=2))
    print(f"{len(jobs)} calls to make ({len(done)} already done) -> {log}")

    client = None
    if not args.dry_run:
        from dotenv import load_dotenv
        from openai import OpenAI
        load_dotenv(ROOT / ".env")
        client = OpenAI(max_retries=0)  # retries are handled (and logged) here

    if any(m not in PRICES for m in args.models) and args.budget_usd is not None:
        raise SystemExit("A --budget-usd run needs prices for every model in PRICES.")
    budget = Budget(args.budget_usd)
    lock = threading.Lock()
    counts = {}
    with ThreadPoolExecutor(max_workers=args.workers) as ex, log.open("a") as fh:
        futs = [ex.submit(run_job, client, j, settings, args.max_retries, args.dry_run, budget) for j in jobs]
        for f in as_completed(futs):
            rec = f.result()
            with lock:
                fh.write(json.dumps(rec) + "\n"); fh.flush()
                counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    print("status counts:", counts)
    if not args.dry_run:
        print(f"estimated spend this invocation: ${budget.spent:.2f}"
              + (f" (cap ${args.budget_usd:.2f})" if args.budget_usd is not None else ""))


if __name__ == "__main__":
    main()
