#!/usr/bin/env python3
"""Live progress of model runs: refreshes every few seconds. Read-only; makes no API calls.

    python analysis/progress.py            # watch all runs (Ctrl-C to stop)
    python analysis/progress.py --once     # print once
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs"
PRICES = {"gpt-5.2": (1.75, 14.00), "gpt-5.6-luna": (0.20, 1.20), "gpt-6-astra": (10.00, 50.00)}
BALANCE_START = 18.75


def scan():
    rows, total = [], 0.0
    for d in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        log, man = d / "calls.jsonl", d / "manifest.json"
        if not log.exists():
            continue
        recs = [json.loads(l) for l in log.read_text().splitlines() if l.strip()]
        planned = json.loads(man.read_text()).get("n_jobs_pending", 0) if man.exists() else 0
        planned += json.loads(man.read_text()).get("n_already_done", 0) if man.exists() else 0
        status, cost = {}, 0.0
        for r in recs:
            status[r["status"]] = status.get(r["status"], 0) + 1
            for a in r["attempts"]:
                u = (a.get("response") or {}).get("usage") or {}
                pi, po = PRICES.get(r["model_requested"], (0, 0))
                cost += (u.get("input_tokens", 0) * pi + u.get("output_tokens", 0) * po) / 1e6
        total += cost
        rate = eta = None
        if recs:
            t0 = min(datetime.fromisoformat(r["started_utc"]) for r in recs)
            t1 = max(datetime.fromisoformat(r.get("finished_utc", r["started_utc"])) for r in recs)
            mins = max((t1 - t0).total_seconds() / 60, 1e-9)
            rate = len(recs) / mins
            if planned > len(recs):
                eta = (planned - len(recs)) / rate
        rows.append((d.name, len(recs), planned, status, cost, rate, eta))
    return rows, total


def show(rows, total):
    os.system("clear")
    print(f"Model runs — {datetime.now().strftime('%H:%M:%S')}   (estimates from logged tokens × public prices)\n")
    print(f"{'run':16s} {'done':>6s} / {'planned':<7s} {'%':>5s}  {'spent':>7s}  {'calls/min':>9s}  {'ETA':>8s}  status")
    for name, n, planned, status, cost, rate, eta in rows:
        pct = f"{100 * n / planned:5.1f}" if planned else "  -  "
        bar = "#" * int(20 * n / planned) if planned else ""
        print(f"{name:16s} {n:6d} / {planned:<7d} {pct}  ${cost:6.2f}  {rate or 0:9.1f}  "
              f"{(f'{eta:5.0f} min' if eta else 'done'):>8s}  {status}  {bar}")
    print(f"\nTotal estimated spend: ${total:.2f}   est. left of ${BALANCE_START:.2f}: ${BALANCE_START - total:.2f}")
    print("Your OpenAI dashboard balance is authoritative (it lags by a few minutes). Ctrl-C to stop watching.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--every", type=float, default=5)
    a = ap.parse_args()
    while True:
        show(*scan())
        if a.once:
            break
        time.sleep(a.every)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
