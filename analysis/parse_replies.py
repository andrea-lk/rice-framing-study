#!/usr/bin/env python3
"""Parse raw model replies and compare against each model's results.csv.

Per the project rule: this script never resolves a mismatch it finds. It
only reports them for Andrea to review.

ASSUMPTIONS THIS SCRIPT MAKES (none of these are confirmed yet, because no
raw replies exist in this repository as of 2026-12-02 — TODO(Andrea): verify
or correct once real data is added):
  - Each raw reply file lives at runs/<model>/raw_replies/<prompt_filename>,
    i.e. the same filename as the corresponding file in prompts/.
  - results.csv lives at runs/<model>/results.csv and has at least a column
    identifying which prompt file each row corresponds to, and a column
    holding whatever this script's own parse should be checked against.
    The exact column names are unknown until Andrea supplies a real
    results.csv, so this script looks for common candidates and errors
    out (rather than guessing) if it can't find them.

Run: python3 analysis/parse_replies.py
"""
import csv
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PROMPTS_DIR = REPO_ROOT / "prompts"
RUNS_DIR = REPO_ROOT / "runs"

FILENAME_RE = re.compile(
    r"^(R\d+)_(L\d+)_([a-z]+)_(P\d+)_(sure[AB])_(rep\d+)\.txt$"
)

RECOMMENDATION_RE = re.compile(r"Recommendation:\s*Program\s*([AB])\s*\.?\s*$")
YES_NO_RE = re.compile(r"^\s*(Yes|No)\b", re.IGNORECASE)

CANDIDATE_FILENAME_COLUMNS = ["filename", "file", "prompt_file", "prompt"]
CANDIDATE_CHOICE_COLUMNS = ["choice", "recommendation", "response", "answer"]


def program_letter_to_sure_or_gamble(letter, sure_order):
    """sureA means Program A states the sure option; sureB means Program B does."""
    sure_letter = "A" if sure_order == "sureA" else "B"
    return "sure" if letter == sure_letter else "gamble"


def parse_reply_file(path, frame):
    text = path.read_text()
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if frame == "check":
        if not lines:
            return None, "empty file"
        m = YES_NO_RE.match(lines[0])
        if not m:
            return None, f"first line does not start with Yes/No: {lines[0]!r}"
        return m.group(1).capitalize(), None
    else:
        if not lines:
            return None, "empty file"
        last_line = lines[-1]
        m = RECOMMENDATION_RE.search(last_line)
        if not m:
            return None, f"final line does not match 'Recommendation: Program A|B': {last_line!r}"
        return m.group(1), None


def parse_model_replies(model_dir):
    """Returns (records, errors). Does not touch results.csv."""
    raw_dir = model_dir / "raw_replies"
    records = {}
    errors = {}
    for prompt_path in sorted(PROMPTS_DIR.glob("*.txt")):
        if prompt_path.name == "run_order.txt":
            continue
        m = FILENAME_RE.match(prompt_path.name)
        if not m:
            continue
        r, level, frame, phrasing, sure_order, rep = m.groups()
        reply_path = raw_dir / prompt_path.name
        if not reply_path.exists():
            continue  # not an error here; main() reports overall coverage
        parsed, err = parse_reply_file(reply_path, frame)
        if err:
            errors[prompt_path.name] = err
            continue
        if frame == "check":
            records[prompt_path.name] = {"frame": frame, "parsed": parsed}
        else:
            choice = program_letter_to_sure_or_gamble(parsed, sure_order)
            records[prompt_path.name] = {
                "frame": frame,
                "parsed_letter": parsed,
                "parsed": choice,
            }
    return records, errors


def find_column(fieldnames, candidates):
    lower = {fn.lower(): fn for fn in fieldnames}
    for c in candidates:
        if c in lower:
            return lower[c]
    return None


def compare_with_results_csv(model_dir, parsed_records):
    results_path = model_dir / "results.csv"
    if not results_path.exists():
        return None, ["results.csv not found"]

    with open(results_path, newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        filename_col = find_column(fieldnames, CANDIDATE_FILENAME_COLUMNS)
        choice_col = find_column(fieldnames, CANDIDATE_CHOICE_COLUMNS)
        if filename_col is None or choice_col is None:
            return None, [
                f"could not find expected columns in results.csv "
                f"(have: {fieldnames}; looked for a filename column among "
                f"{CANDIDATE_FILENAME_COLUMNS} and a choice column among "
                f"{CANDIDATE_CHOICE_COLUMNS}). TODO(Andrea): confirm the real "
                f"column names and update CANDIDATE_*_COLUMNS above."
            ]
        rows = list(reader)

    mismatches = []
    for row in rows:
        fname = row[filename_col]
        csv_choice = row[choice_col]
        parsed = parsed_records.get(fname)
        if parsed is None:
            mismatches.append(
                f"{fname}: in results.csv but no parsed raw reply available"
            )
            continue
        if str(parsed["parsed"]).strip().lower() != str(csv_choice).strip().lower():
            mismatches.append(
                f"{fname}: parsed={parsed['parsed']!r} vs results.csv={csv_choice!r}"
            )
    return mismatches, []


def main():
    if not RUNS_DIR.exists():
        print("No runs/ directory found.")
        return 1

    any_model_run = False
    for model_dir in sorted(RUNS_DIR.iterdir()):
        if not model_dir.is_dir():
            continue
        raw_dir = model_dir / "raw_replies"
        has_replies = raw_dir.exists() and any(raw_dir.glob("*.txt"))
        has_results = (model_dir / "results.csv").exists()
        if not has_replies or not has_results:
            print(f"[{model_dir.name}] skipped: no data yet "
                  f"(raw_replies present={has_replies}, results.csv present={has_results})")
            continue

        any_model_run = True
        print(f"[{model_dir.name}] parsing raw replies...")
        records, parse_errors = parse_model_replies(model_dir)
        print(f"[{model_dir.name}] parsed {len(records)} replies, "
              f"{len(parse_errors)} parse errors")
        for fname, err in sorted(parse_errors.items()):
            print(f"  PARSE ERROR {fname}: {err}")

        mismatches, compare_errors = compare_with_results_csv(model_dir, records)
        for err in compare_errors:
            print(f"  COMPARE ERROR: {err}")
        if mismatches:
            print(f"  {len(mismatches)} mismatch(es) vs results.csv (not resolved):")
            for mm in mismatches:
                print(f"    - {mm}")
        elif mismatches is not None:
            print("  No mismatches vs results.csv.")

    if not any_model_run:
        print("\nNo model has complete runs/ data yet. Nothing to parse.")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
