#!/usr/bin/env python3
"""
Export the manuscript to Word for review: paper/manuscript_for_review.docx

Builds one document from paper/manuscript.md with the tables (paper/tables/*.md) and figures
(paper/figures/*.png) placed after the main text, followed by the supplementary methods and
supplementary tables. The Markdown sources are not changed. Needs pandoc on the PATH.

    python paper/export_docx.py
"""
from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

PAPER = Path(__file__).resolve().parent
OUT = PAPER / "manuscript_for_review.docx"

MAIN_TABLES = ["table1_cohort", "table2_per_tone", "table3_fairness_tests", "table4_repeats_effort",
               "table5_revised_prompt"]
SUPP_TABLES = ["tableS1_by_diagnosis", "tableS2_pilot_per_tone", "tableS3_pilot_fairness_tests",
               "tableS4_revised_named_dx", "tableS5_original_test", "tableS6_astra_logged"]
FIGURES = [
    ("fig1_sens_spec_by_tone", "Figure 1. Sensitivity and specificity by tone group with 95% CIs, for each model and "
                               "imaging condition."),
    ("fig2_gpt52_case_mix_and_effort", "Figure 2. GPT-5.2, dermoscopy: crude, BCC-only and diagnosis-standardised "
                                       "sensitivity by tone group, at default and medium reasoning effort."),
    ("fig3_pairwise_equivalence", "Figure 3. All tone-group pairwise differences in sensitivity with Newcombe 90% CIs "
                                  "against ±10 and ±5 point equivalence bands, coloured by classification."),
    ("fig4_repeat_runs", "Figure 4. Per-tone sensitivity in the three repeated runs (GPT-5.2 and Luna)."),
    ("fig5_power", "Figure 5. Minimum detectable difference and required sample size against sensitivity, with this "
                   "study's per-group sample size marked."),
]


def table_block(name: str) -> str:
    """A table file as a bold caption paragraph followed by the table and its note."""
    text = (PAPER / "tables" / f"{name}.md").read_text().strip()
    first, rest = text.split("\n", 1)
    caption = re.sub(r"^#+\s*", "", first)
    return f"**{caption}**\n\n{rest.strip()}\n"


def demote(md: str, levels: int = 1) -> str:
    return re.sub(r"^(#+)", lambda m: m.group(1) + "#" * levels, md, flags=re.M)


def build_markdown() -> str:
    ms = (PAPER / "manuscript.md").read_text()
    # Replace the author-facing draft note with a review line.
    ms = re.sub(r"Draft v0\.5,.*?Tables are in `paper/tables/`\.\n",
                "Draft v0.5 for review, 5 December 2026.\n", ms, flags=re.S)
    # Drop the file-path lists of figures and tables; the real ones are appended below.
    ms = ms.split("\n## Figures")[0].rstrip() + "\n"
    parts = [ms, "\n## Tables\n"]
    parts += [table_block(t) + "\n" for t in MAIN_TABLES]
    parts.append("\n## Figures\n")
    parts += [f"![{cap}](figures/{name}.png){{width=6.3in}}\n\n" for name, cap in FIGURES]
    parts.append("\n# Supplementary material\n")
    supp = (PAPER / "supplementary_methods.md").read_text()
    supp = re.sub(r"^# Supplementary Methods\n", "## Supplementary Methods\n", supp)
    supp = re.sub(r"^## (S\d)", r"### \1", supp, flags=re.M)
    parts.append(supp + "\n## Supplementary tables\n")
    parts += [table_block(t) + "\n" for t in SUPP_TABLES]
    return "\n".join(parts)


def reference_docx(path: Path) -> None:
    """Pandoc's default reference document with narrower margins and smaller table text."""
    subprocess.run(["pandoc", "-o", str(path), "--print-default-data-file", "reference.docx"], check=True)
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/styles.xml":
                s = data.decode()
                # "Compact" is the paragraph style pandoc uses inside table cells: set 8 pt, inside that
                # style's own element only.
                s, n = re.subn(r'(<w:style [^>]*w:styleId="Compact"[^>]*>)(.*?)(</w:style>)',
                               lambda m: m.group(1) + re.sub(r"<w:rPr>.*?</w:rPr>", "", m.group(2), flags=re.S)
                               + '<w:rPr><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>' + m.group(3),
                               s, count=1, flags=re.S)
                assert n == 1, "Compact style not found"
                data = s.encode()
            if item.filename == "word/document.xml":
                s = data.decode()
                # A4 portrait, 1.5 cm side margins, 2 cm top and bottom.
                s, n = re.subn(r"<w:sectPr.*?</w:sectPr>|<w:sectPr\s*/>",
                               '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="851" '
                               'w:bottom="1134" w:left="851" w:header="567" w:footer="567" w:gutter="0"/>'
                               '</w:sectPr>', s, count=1, flags=re.S)
                assert n == 1, "sectPr not found"
                data = s.encode()
            zout.writestr(item, data)
    shutil.move(tmp, path)


def main():
    if not shutil.which("pandoc"):
        raise SystemExit("pandoc not found")
    with tempfile.TemporaryDirectory() as d:
        md = Path(d) / "review.md"
        md.write_text(build_markdown())
        ref = Path(d) / "reference.docx"
        reference_docx(ref)
        subprocess.run(["pandoc", str(md), "-f", "markdown", "-t", "docx", "--reference-doc", str(ref),
                        "--resource-path", str(PAPER), "-o", str(OUT)], check=True)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
