#!/usr/bin/env python3
"""
Summarise token use, failures and settings from a run log (analysis/runs/<tag>/calls.jsonl), and project the
token totals (and cost, if prices are given) for the planned re-run.

  python analysis/summarise_usage.py --run-tag pilot \
      --price gpt-5.2=IN,OUT --price gpt-5.6-luna=IN,OUT --price gpt-6-astra=IN,OUT

IN/OUT are USD per 1M input / output tokens. In OpenAI usage, output tokens INCLUDE reasoning tokens.
Projection = mean tokens per successful call × planned calls (default: 460 lesions × 3 repeats for Part A
plus × 1 for Part B, per condition). Failed attempts that still consumed tokens are counted in the observed totals.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

RUNS = Path(__file__).resolve().parent / "runs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-tag", required=True)
    ap.add_argument("--price", action="append", default=[], help="model=in_per_M,out_per_M")
    ap.add_argument("--lesions", type=int, default=460)
    ap.add_argument("--repeats-a", type=int, default=3)
    ap.add_argument("--repeats-b", type=int, default=1)
    args = ap.parse_args()
    prices = {p.split("=")[0]: tuple(map(float, p.split("=")[1].split(","))) for p in args.price}

    recs = [json.loads(l) for l in (RUNS / args.run_tag / "calls.jsonl").read_text().splitlines()]
    rows = []
    for r in recs:
        for a in r["attempts"]:
            u = (a.get("response") or {}).get("usage") or {}
            rows.append({
                "model": r["model_requested"], "condition": r["condition"], "lesion_id": r["lesion_id"],
                "call_status": r["status"], "attempt": a["attempt"], "error": a.get("error", ""),
                "parse_status": a.get("parse_status", ""), "latency_s": a.get("latency_s"),
                "model_returned": (a.get("response") or {}).get("model"),
                "reasoning": json.dumps((a.get("response") or {}).get("reasoning")),
                "temperature": (a.get("response") or {}).get("temperature"),
                "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                "reasoning_tokens": (u.get("output_tokens_details") or {}).get("reasoning_tokens"),
            })
    df = pd.DataFrame(rows)
    out = RUNS / args.run_tag
    df.to_csv(out / "attempts.csv", index=False)

    calls = pd.DataFrame([{"model": r["model_requested"], "condition": r["condition"], "status": r["status"],
                           "n_attempts": len(r["attempts"])} for r in recs])
    print("== Calls by status\n", calls.groupby(["model", "condition", "status"]).size().to_string())
    print("\n== Attempts with errors / parse problems")
    bad = df[(df.error != "") | (df.parse_status.isin(["", "ok"]) == False)]  # noqa: E712
    print(bad[["model", "condition", "lesion_id", "attempt", "error", "parse_status"]].to_string() if len(bad) else "none")
    ok = df[df.input_tokens.notna()]
    if ok.empty:
        print("\nNo usage recorded."); return
    print("\n== Settings echoed by the API")
    print(ok.groupby(["model", "model_returned", "reasoning", "temperature"], dropna=False).size().to_string())

    g = ok.groupby(["model", "condition"]).agg(
        attempts=("input_tokens", "size"), in_mean=("input_tokens", "mean"), out_mean=("output_tokens", "mean"),
        out_max=("output_tokens", "max"), reasoning_mean=("reasoning_tokens", "mean"),
        latency_mean_s=("latency_s", "mean"), in_total=("input_tokens", "sum"), out_total=("output_tokens", "sum"))
    planned = args.lesions * (args.repeats_a + args.repeats_b)
    g["planned_calls"] = planned
    g["proj_in_M"] = g.in_mean * planned / 1e6
    g["proj_out_M"] = g.out_mean * planned / 1e6
    g["proj_hours_serial"] = g.latency_mean_s * planned / 3600
    if prices:
        g["observed_cost_usd"] = [
            (r.in_total * prices[m][0] + r.out_total * prices[m][1]) / 1e6 if m in prices else float("nan")
            for (m, _), r in g.iterrows()]
        g["proj_cost_usd"] = [
            (r.proj_in_M * prices[m][0] + r.proj_out_M * prices[m][1]) if m in prices else float("nan")
            for (m, _), r in g.iterrows()]
    print(f"\n== Token use per attempt and projection ({planned} calls per model x condition: "
          f"{args.lesions} lesions x ({args.repeats_a} Part A + {args.repeats_b} Part B))")
    print(g.round(3).to_string())
    g.to_csv(out / "usage_summary.csv")


if __name__ == "__main__":
    main()
