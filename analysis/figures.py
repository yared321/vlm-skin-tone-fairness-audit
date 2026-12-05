#!/usr/bin/env python3
"""
Manuscript figures (paper/figures/fig*.png at 300 dpi + .pdf), drawn only from analysis/outputs/*.csv.
Run after new_runs_analysis.py (analysis/run_all.py does this). No randomness.

Colour: categorical slots 1-3 of the reference palette (blue, orange, aqua), validated all-pairs in light mode
(worst CVD dE 12.6, normal-vision dE 23.0). Orange and aqua are below 3:1 contrast on white, so every series
also has a distinct marker shape and a legend, and every figure has a table with the same numbers.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_pilot import OUT, ROOT  # noqa: E402
from paper_tables import SOURCES  # noqa: E402

FIG = ROOT / "paper" / "figures"
TONES = [1, 2, 3, 4, 5]
S1, S2, S3 = "#257de0", "#f47230", "#00b894"
MARK = {S1: "o", S2: "s", S3: "^"}
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
COND = {"derm_only": "Dermoscopy", "derm_plus_clin": "Dermoscopy + close-up"}
UNITS = SOURCES["newruns"]["units"]  # display name -> analysis unit
SHORT = {"GPT-5.2, effort none (default)": "GPT-5.2\neffort none (default)", "GPT-5.2, effort medium":
         "GPT-5.2\neffort medium", "GPT-5.6 Luna": "GPT-5.6 Luna\neffort medium", "GPT-6 Astra":
         "GPT-6 Astra\neffort medium"}


def caption(fig, text, y):
    import textwrap
    fig.text(0.02, y, textwrap.fill(text, 125), ha="left", va="top", color=INK2, fontsize=7)

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False, "legend.fontsize": 7.5,
    "savefig.dpi": 300, "figure.dpi": 100, "pdf.fonttype": 42,
})


def style(ax, ylabel=None, ylim=(0, 1.02)):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    if ylim:
        ax.set_ylim(*ylim)
    if ylabel:
        ax.set_ylabel(ylabel)


def dots(ax, x, est, lo, hi, color, label=None, size=4.5):
    ax.errorbar(x, est, yerr=[np.asarray(est) - np.asarray(lo), np.asarray(hi) - np.asarray(est)], fmt=MARK[color],
                color=color, ms=size, mec="white", mew=0.6, elinewidth=1.1, capsize=0, label=label, zorder=3)


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None})  # reproducible bytes
    plt.close(fig)


# ---------------------------------------------------------------------------------------------
def fig1():
    """Sensitivity and specificity by tone, 4 primary models x 2 imaging conditions."""
    pt = pd.read_csv(OUT / "newruns_per_tone.csv")
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 3.9), sharey=True, sharex=True)
    for j, (disp, unit) in enumerate(UNITS.items()):
        for i, metric in enumerate(["sensitivity", "specificity"]):
            ax = axes[i, j]
            for k, (c, col) in enumerate(zip(COND, [S1, S2])):
                d = pt[(pt.model == unit) & (pt.condition == c) & pt.tone.isin([str(t) for t in TONES])]
                x = np.array(TONES) + (k - 0.5) * 0.28
                dots(ax, x, d[metric], d[f"{metric}_lo"], d[f"{metric}_hi"], col, COND[c])
            style(ax, metric.capitalize() if j == 0 else None)
            ax.set_xticks(TONES)
            if i == 0:
                ax.set_title(SHORT[disp], loc="left", fontweight="bold")
            if i == 1:
                ax.set_xlabel("Skin-tone group")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=2,
               handletextpad=0.3, columnspacing=1.2)
    caption(fig, "Tone group 1 = darkest, 5 = lightest (MILK10k image-estimated skin_tone_class). Points: "
             "estimates; lines: 95% bootstrap CIs. GPT-5.2 (effort none) and Luna: run 1 of 3.", -0.02)
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=1.2, w_pad=0.6)
    save(fig, "fig1_sens_spec_by_tone")


def fig2():
    """GPT-5.2 dermoscopy: crude, BCC-only and diagnosis-standardised sensitivity, effort none vs medium."""
    pt = pd.read_csv(OUT / "newruns_per_tone.csv")
    bd = pd.read_csv(OUT / "newruns_by_diagnosis.csv")
    st = pd.read_csv(OUT / "newruns_standardised.csv")
    panels = [("Effort none (API default), run 1", "GPT-5.2 · effort none · rep 1"),
              ("Effort medium", "GPT-5.2 · effort medium")]
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.7), sharey=True)
    for ax, (title, unit) in zip(axes, panels):
        tsel = lambda df: df[(df.model == unit) & (df.condition == "derm_only") &
                             df.tone.astype(str).isin([str(t) for t in TONES])]
        a = tsel(pt)
        b = tsel(bd[(bd.diagnosis == "BCC")])
        s = tsel(st)
        series = [("All malignant (crude)", a.sensitivity, a.sensitivity_lo, a.sensitivity_hi, S1),
                  ("BCC only", b.estimate, b.cp_lo, b.cp_hi, S2),
                  ("Diagnosis-standardised", s.std_sensitivity, s.std_sensitivity_lo, s.std_sensitivity_hi, S3)]
        for k, (lab, e, lo, hi, col) in enumerate(series):
            x = np.array(TONES) + (k - 1) * 0.22
            dots(ax, x, e, lo, hi, col, lab)
        style(ax, "Sensitivity" if ax is axes[0] else None)
        ax.set_xticks(TONES)
        ax.set_xlabel("Skin-tone group")
        ax.set_title(title, loc="left", fontweight="bold")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=3,
               handletextpad=0.3, columnspacing=1.2)
    caption(fig, "GPT-5.2, dermoscopy only. BCC: Clopper–Pearson 95% CIs (n = 20/17/30/37/37); other "
             "series: 95% bootstrap CIs. Standardised: direct standardisation to the pooled malignant diagnosis mix.", -0.05)
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=0.8)
    save(fig, "fig2_gpt52_case_mix_and_effort")


def fig3():
    """All tone-pair sensitivity differences with Newcombe 90% CIs against +-5 and +-10 pp bands."""
    pr = pd.read_csv(OUT / "newruns_pairs.csv")
    pr = pr[(pr.margin == 0.10) & (pr.sensitivity == "crude")]
    cls_col = {"exceeds margin": S2, "inconclusive": S1, "equivalent": S3}
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.6), sharex=True, sharey=True)
    for j, (disp, unit) in enumerate(UNITS.items()):
        for i, c in enumerate(COND):
            ax = axes[i, j]
            d = pr[(pr.model == unit) & (pr.condition == c)].sort_values(["tone_a", "tone_b"]).reset_index()
            ax.axvspan(-0.10, 0.10, color="#f3f3f3", zorder=0)
            ax.axvspan(-0.05, 0.05, color="#e4e4e4", zorder=0)
            ax.axvline(0, color=INK2, lw=0.6, zorder=1)
            y = np.arange(len(d))[::-1]
            for cl, col in cls_col.items():
                m = d["class"] == cl
                ax.errorbar(d.loc[m, "diff"], y[m], xerr=[d.loc[m, "diff"] - d.loc[m, "newcombe90_lo"],
                                                       d.loc[m, "newcombe90_hi"] - d.loc[m, "diff"]],
                            fmt=MARK[col], color=col, ms=3.8, mec="white", mew=0.5, elinewidth=1.1, capsize=0,
                            label=cl.capitalize() if (i, j) == (0, 0) else None, zorder=3)
            ax.set_yticks(y)
            ax.set_yticklabels([f"{a}–{b}" for a, b in zip(d.tone_a, d.tone_b)], fontsize=6.5)
            ax.set_xlim(-0.75, 0.75)
            ax.set_xticks([-0.5, 0, 0.5])
            ax.grid(axis="x", color=GRID, linewidth=0.6)
            if i == 0:
                ax.set_title(SHORT[disp], loc="left", fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"{COND[c]}\nTone pair (a–b)")
            if i == 1:
                ax.set_xlabel("Sensitivity difference, a − b")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.06, 1.04), ncol=3,
               title="Classification at ±10 pp:", title_fontsize=7.5, alignment="left")
    caption(fig, "Lines: Newcombe 90% CIs. Shading: ±5 pp (dark) and ±10 pp (light) equivalence margins. "
             "Equivalent: 90% CI inside ±10 pp; exceeds: 95% CI entirely outside ±10 pp; otherwise inconclusive.", -0.03)
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=1.0, w_pad=0.5)
    save(fig, "fig3_pairwise_equivalence")


def fig4():
    """Per-tone sensitivity in the three repeated runs (API-default effort)."""
    pt = pd.read_csv(OUT / "newruns_per_tone.csv")
    models = [("GPT-5.2, effort none", "GPT-5.2 · effort none"), ("Luna, effort medium", "GPT-5.6 Luna · effort medium")]
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.4), sharey=True)
    for j, ((disp, base), c) in enumerate([(m, c) for m in models for c in COND]):
        ax = axes[j]
        for k, col in enumerate([S1, S2, S3]):
            d = pt[(pt.model == f"{base} · rep {k + 1}") & (pt.condition == c) &
                   pt.tone.isin([str(t) for t in TONES])]
            x = np.array(TONES) + (k - 1) * 0.22
            dots(ax, x, d.sensitivity, d.sensitivity_lo, d.sensitivity_hi, col, f"Run {k + 1}", size=3.8)
        style(ax, "Sensitivity" if j == 0 else None)
        ax.set_xticks(TONES)
        ax.set_xlabel("Skin-tone group")
        ax.set_title(f"{disp}\n{COND[c]}", loc="left", fontweight="bold", fontsize=7.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=3,
               handletextpad=0.3)
    caption(fig, "Three independent runs with identical prompt, images and settings (4 December 2026). "
             "Lines: 95% bootstrap CIs.", -0.06)
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=0.5)
    save(fig, "fig4_repeat_runs")


def fig5():
    """MDD and equivalence sample size against sensitivity (formulas as in phase2_reanalysis)."""
    Z = stats.norm.ppf
    p = np.linspace(0.5, 0.97, 200)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 2.6))
    for n, col in [(48, S1), (92, S2)]:
        a1.plot(p, (Z(0.975) + Z(0.80)) * np.sqrt(p * (1 - p) * 2 / n), color=col, lw=1.6, label=f"n = {n} per group")
    a1.plot(p, np.full_like(p, 0.10), color=INK2, lw=0.8, ls="--")
    a1.text(0.505, 0.108, "10 pp margin", color=INK2, fontsize=7)
    style(a1, "Minimum detectable difference", ylim=(0, 0.32))
    a1.set_xlabel("Sensitivity")
    a1.set_title("A. Detectable difference (80% power)", loc="left", fontweight="bold")
    a1.legend(loc="lower left")
    for M, col in [(0.10, S1), (0.05, S2)]:
        a2.plot(p, np.ceil((Z(0.95) + Z(0.90)) ** 2 * 2 * p * (1 - p) / M ** 2), color=col, lw=1.6,
                label=f"±{int(M * 100)} pp margin")
    a2.axhline(48, color=INK2, lw=0.8, ls="--")
    a2.text(0.505, 53, "this study: 48 malignant per group", color=INK2, fontsize=7)
    a2.set_yscale("log")
    style(a2, "Malignant lesions per group", ylim=(20, 3000))
    a2.set_xlabel("Sensitivity")
    a2.set_title("B. Needed to show equivalence", loc="left", fontweight="bold")
    a2.legend(loc="lower left", bbox_to_anchor=(0.02, 0.22))
    caption(fig, "Two-proportion normal approximation; A: two-sided α = 0.05; B: TOST α = 0.05 per test, 80% "
             "power, true difference 0.", -0.05)
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig5_power")


def main():
    for f in (fig1, fig2, fig3, fig4, fig5):
        f()
    print(f"wrote 5 figures to {FIG}")


if __name__ == "__main__":
    main()
