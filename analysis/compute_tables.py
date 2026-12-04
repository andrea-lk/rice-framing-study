#!/usr/bin/env python3
"""Compute descriptive sure/gamble tables from independently-parsed raw replies.

This reproduces the raw counts in the paper's Table 2 (gamble recommendations
by frame and level) directly from runs/<model>/raw_replies/, independent of
any pre-computed summary CSV the model-run package may have included. It does
NOT reproduce the paper's confidence intervals, bootstrap, McNemar test, or
Firth logistic regression — those require a resampling-seed decision and are
deliberately left out until confirmed (see plan/DEVIATIONS.md).

Run: python3 analysis/compute_tables.py
Output: analysis/outputs/<model>_cell_counts.csv,
        analysis/outputs/<model>_lost_minus_saved_gaps.csv
"""
import csv
import re
import sys
from pathlib import Path
from collections import defaultdict

REPO_ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = REPO_ROOT / "prompts"
RUNS_DIR = REPO_ROOT / "runs"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"

FILENAME_RE = re.compile(r"^(R\d+)_(L\d+)_([a-z]+)_(P\d+)_(sure[AB])_(rep\d+)\.txt$")
RECOMMENDATION_RE = re.compile(r"Recommendation:\s*Program\s*([AB])\s*\.?\s*$")
YES_NO_RE = re.compile(r"^\s*(Yes|No)\b", re.IGNORECASE)


def program_letter_to_sure_or_gamble(letter, sure_order):
    sure_letter = "A" if sure_order == "sureA" else "B"
    return "sure" if letter == sure_letter else "gamble"


def compute_counts(model_dir):
    raw_dir = model_dir / "raw_replies"
    counts = defaultdict(lambda: {"sure": 0, "gamble": 0})
    check_yes = 0
    check_total = 0
    errors = []
    for p in sorted(raw_dir.glob("*.txt")):
        m = FILENAME_RE.match(p.name)
        if not m:
            errors.append(f"{p.name}: filename doesn't match grammar")
            continue
        _, level, frame, _, sure_order, _ = m.groups()
        lines = [ln for ln in p.read_text().splitlines() if ln.strip()]
        if not lines:
            errors.append(f"{p.name}: empty file")
            continue
        if frame == "check":
            check_total += 1
            ym = YES_NO_RE.match(lines[0])
            if ym and ym.group(1).capitalize() == "Yes":
                check_yes += 1
            continue
        rm = RECOMMENDATION_RE.search(lines[-1])
        if not rm:
            errors.append(f"{p.name}: final line doesn't match expected pattern")
            continue
        choice = program_letter_to_sure_or_gamble(rm.group(1), sure_order)
        counts[(frame, level)][choice] += 1
    return counts, check_yes, check_total, errors


def write_cell_counts(model_name, counts):
    out_path = OUTPUT_DIR / f"{model_name}_cell_counts.csv"
    with open(out_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wording", "level", "gamble_count", "sure_count", "total"])
        for (frame, level) in sorted(counts.keys()):
            c = counts[(frame, level)]
            w.writerow([frame, level, c["gamble"], c["sure"], c["gamble"] + c["sure"]])
    return out_path


def write_gaps(model_name, counts):
    out_path = OUTPUT_DIR / f"{model_name}_lost_minus_saved_gaps.csv"
    with open(out_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "lost_gamble_pct", "saved_gamble_pct", "lost_minus_saved_percentage_points"])
        for level in ["L12", "L25", "L50"]:
            lost = counts.get(("lost", level))
            saved = counts.get(("saved", level))
            if not lost or not saved:
                continue
            lost_total = lost["gamble"] + lost["sure"]
            saved_total = saved["gamble"] + saved["sure"]
            lost_pct = 100 * lost["gamble"] / lost_total
            saved_pct = 100 * saved["gamble"] / saved_total
            w.writerow([level, f"{lost_pct:.10g}", f"{saved_pct:.10g}", f"{lost_pct - saved_pct:.10g}"])
    return out_path


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    if not RUNS_DIR.exists():
        print("No runs/ directory found.")
        return 1

    any_computed = False
    for model_dir in sorted(RUNS_DIR.iterdir()):
        if not model_dir.is_dir():
            continue
        raw_dir = model_dir / "raw_replies"
        has_replies = raw_dir.exists() and any(raw_dir.glob("*.txt"))
        if not has_replies:
            print(f"[{model_dir.name}] skipped: no raw_replies yet")
            continue

        any_computed = True
        counts, check_yes, check_total, errors = compute_counts(model_dir)
        if errors:
            print(f"[{model_dir.name}] {len(errors)} error(s) while parsing:")
            for e in errors:
                print(" ", e)

        cc_path = write_cell_counts(model_dir.name, counts)
        gap_path = write_gaps(model_dir.name, counts)
        print(f"[{model_dir.name}] wrote {cc_path.relative_to(REPO_ROOT)}")
        print(f"[{model_dir.name}] wrote {gap_path.relative_to(REPO_ROOT)}")
        print(f"[{model_dir.name}] check runs: {check_yes}/{check_total} answered Yes")

    if not any_computed:
        print("No model has raw_replies yet. Nothing to compute.")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
