#!/usr/bin/env python3
"""Audit the 400 rice-framing prompt files for internal consistency.

For each matched set (same scenario replicate R, level L, phrasing P,
program order sure A/B, and repeat), checks that the saved / lost / both /
check versions agree on total quintales, sure amount, and gamble chance;
that saved + lost = total; and that each cell has the expected number of
files. Does not resolve or guess at any mismatch it finds — it only reports.

Run: python3 audit/audit_prompts.py
Output: audit/audit_output.txt
"""
import re
import sys
from pathlib import Path
from collections import defaultdict

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
OUTPUT_FILE = Path(__file__).resolve().parent / "audit_output.txt"

FILENAME_RE = re.compile(
    r"^(R\d+)_(L\d+)_([a-z]+)_(P\d+)_(sure[AB])_(rep\d+)\.txt$"
)

FRACTION_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9,
}
FRACTION_DEN = {
    "half": 2, "halves": 2, "third": 3, "thirds": 3,
    "quarter": 4, "quarters": 4, "fifth": 5, "fifths": 5,
    "sixth": 6, "sixths": 6, "seventh": 7, "sevenths": 7,
    "eighth": 8, "eighths": 8, "ninth": 9, "ninths": 9,
    "tenth": 10, "tenths": 10,
}

# The "total quintales threatened" sentence is worded differently across the
# three phrasing variants (confirmed by inspecting P0/P1/P2 files directly):
#   P0: "...threatens 90 quintales of the rice she expects to harvest."
#   P1: "...threatening 90 quintales of her expected harvest."
#   P2: "...putting 90 quintales of the rice she expects to harvest at risk."
TOTAL_RE = re.compile(r"(?:threatens|threatening|putting) (\d+) quintales")

SAVED_SURE_RE = re.compile(r"Exactly (\d+) quintales will be saved for certain")
LOST_SURE_RE = re.compile(r"Exactly (\d+) quintales will be lost for certain")
BOTH_SURE_RE = re.compile(
    r"(\d+) quintales will be saved and (\d+) quintales will be lost, for certain"
)

# All four gamble-line patterns below are standardized by the parser into a
# common pair of probabilities: p_all_saved (= p_none_lost, since "all saved"
# and "none lost" are the same event) and p_none_saved (= p_all_lost). This
# lets matched sets be compared on a semantically consistent basis instead of
# on raw phrase order, which differs between the saved- and lost-worded
# sentences (confirmed by inspecting sample files: the lost-frame sentence
# states the "none lost" probability first, then "all lost").
SAVED_GAMBLE_RE = re.compile(
    r"a ([a-z]+-[a-z]+) chance that all (\d+) quintales will be saved "
    r"and a ([a-z]+-[a-z]+) chance that no quintales will be saved"
)
LOST_GAMBLE_RE = re.compile(
    r"a ([a-z]+-[a-z]+) chance that no quintales will be lost "
    r"and a ([a-z]+-[a-z]+) chance that all (\d+) quintales will be lost"
)
BOTH_GAMBLE_RE = re.compile(
    r"a ([a-z]+-[a-z]+) chance that all (\d+) quintales will be saved and none lost, "
    r"and a ([a-z]+-[a-z]+) chance that none will be saved and all (\d+) quintales will be lost"
)


def frac_value(phrase):
    num_word, den_word = phrase.split("-")
    num = FRACTION_NUM.get(num_word)
    den = FRACTION_DEN.get(den_word)
    if num is None or den is None:
        return None
    return num / den


def _check_complementary(p_all_saved, p_none_saved, errors):
    va, vb = frac_value(p_all_saved), frac_value(p_none_saved)
    if va is None or vb is None:
        errors.append(f"unrecognized fraction word(s): {p_all_saved!r}, {p_none_saved!r}")
        return None, None
    if abs((va + vb) - 1.0) > 1e-9:
        errors.append(f"gamble probabilities do not sum to 1: {p_all_saved} + {p_none_saved}")
    return va, vb


def parse_saved_block(text):
    sure_m = SAVED_SURE_RE.search(text)
    gamble_m = SAVED_GAMBLE_RE.search(text)
    errors = []
    if not sure_m:
        errors.append("could not find saved sure-amount line")
    if not gamble_m:
        errors.append("could not find saved gamble line")
    if errors:
        return None, errors
    # "chance that all N saved" = p_all_saved; "chance that no N saved" = p_none_saved
    p_all_saved, amount, p_none_saved = gamble_m.group(1), int(gamble_m.group(2)), gamble_m.group(3)
    va, vb = _check_complementary(p_all_saved, p_none_saved, errors)
    return {
        "sure_saved": int(sure_m.group(1)),
        "gamble_total": amount,
        "p_all_saved": p_all_saved,
        "p_all_saved_value": va,
    }, errors


def parse_lost_block(text):
    sure_m = LOST_SURE_RE.search(text)
    gamble_m = LOST_GAMBLE_RE.search(text)
    errors = []
    if not sure_m:
        errors.append("could not find lost sure-amount line")
    if not gamble_m:
        errors.append("could not find lost gamble line")
    if errors:
        return None, errors
    # "chance that no N lost" = p_all_saved (same event as "all saved");
    # "chance that all N lost" = p_none_saved (same event as "none saved").
    p_all_saved, p_none_saved, amount = gamble_m.group(1), gamble_m.group(2), int(gamble_m.group(3))
    va, vb = _check_complementary(p_all_saved, p_none_saved, errors)
    return {
        "sure_lost": int(sure_m.group(1)),
        "gamble_total": amount,
        "p_all_saved": p_all_saved,
        "p_all_saved_value": va,
    }, errors


def parse_both_block(text):
    sure_m = BOTH_SURE_RE.search(text)
    gamble_m = BOTH_GAMBLE_RE.search(text)
    errors = []
    if not sure_m:
        errors.append("could not find both sure-amount line")
    if not gamble_m:
        errors.append("could not find both gamble line")
    if errors:
        return None, errors
    # "chance that all saved and none lost" = p_all_saved;
    # "chance that none saved and all lost" = p_none_saved.
    p_all_saved, amt1, p_none_saved, amt2 = (
        gamble_m.group(1), int(gamble_m.group(2)),
        gamble_m.group(3), int(gamble_m.group(4)),
    )
    va, vb = _check_complementary(p_all_saved, p_none_saved, errors)
    if amt1 != amt2:
        errors.append(f"both-frame gamble amounts disagree: {amt1} vs {amt2}")
    return {
        "sure_saved": int(sure_m.group(1)),
        "sure_lost": int(sure_m.group(2)),
        "gamble_total": amt1,
        "p_all_saved": p_all_saved,
        "p_all_saved_value": va,
    }, errors


def parse_check_block(text):
    errors = []
    parts = re.split(r"Description 2", text)
    if len(parts) != 2:
        return None, ["could not split check file into Description 1 / Description 2"]
    desc1, desc2 = parts[0], parts[1]
    saved_data, saved_errs = parse_saved_block(desc1)
    lost_data, lost_errs = parse_lost_block(desc2)
    errors.extend(f"Description 1: {e}" for e in saved_errs)
    errors.extend(f"Description 2: {e}" for e in lost_errs)
    if saved_data is None or lost_data is None:
        return None, errors
    if saved_data["gamble_total"] != lost_data["gamble_total"]:
        errors.append(
            f"Description 1/2 gamble totals disagree: "
            f"{saved_data['gamble_total']} vs {lost_data['gamble_total']}"
        )
    if saved_data["p_all_saved"] != lost_data["p_all_saved"]:
        errors.append(
            f"Description 1/2 gamble probabilities disagree: "
            f"{saved_data['p_all_saved']} vs {lost_data['p_all_saved']}"
        )
    return {
        "sure_saved": saved_data["sure_saved"],
        "sure_lost": lost_data["sure_lost"],
        "gamble_total": saved_data["gamble_total"],
        "p_all_saved": saved_data["p_all_saved"],
        "p_all_saved_value": saved_data["p_all_saved_value"],
    }, errors


def parse_file(path):
    text = path.read_text()
    errors = []
    total_m = TOTAL_RE.search(text)
    if not total_m:
        errors.append("could not find total-quintales ('threatens N quintales') line")
        total = None
    else:
        total = int(total_m.group(1))

    m = FILENAME_RE.match(path.name)
    if not m:
        errors.append("filename does not match expected grammar")
        return None, errors
    r, level, frame, phrasing, sure_order, rep = m.groups()

    if frame == "saved":
        data, errs = parse_saved_block(text)
    elif frame == "lost":
        data, errs = parse_lost_block(text)
    elif frame == "both":
        data, errs = parse_both_block(text)
    elif frame == "check":
        data, errs = parse_check_block(text)
    else:
        data, errs = None, [f"unrecognized frame type {frame!r}"]

    errors.extend(errs)
    if data is None:
        return None, errors

    record = {
        "filename": path.name,
        "R": r, "L": level, "frame": frame, "P": phrasing,
        "sure_order": sure_order, "rep": rep,
        "total": total,
        **data,
    }

    if "sure_saved" in record and "sure_lost" in record and record["total"] is not None:
        if record["sure_saved"] + record["sure_lost"] != record["total"]:
            errors.append(
                f"saved + lost != total: {record['sure_saved']} + "
                f"{record['sure_lost']} != {record['total']}"
            )
    if record["total"] is not None and record["gamble_total"] != record["total"]:
        errors.append(
            f"gamble total != stated total: {record['gamble_total']} != {record['total']}"
        )

    return record, errors


def main():
    lines = []
    def out(s=""):
        lines.append(s)

    files = sorted(PROMPTS_DIR.glob("*.txt"))
    files = [f for f in files if f.name != "run_order.txt"]
    out(f"Audited {len(files)} prompt files in prompts/")
    out("=" * 70)

    records = {}
    per_file_errors = {}
    for f in files:
        record, errors = parse_file(f)
        if record is not None:
            records[f.name] = record
        if errors:
            per_file_errors[f.name] = errors

    if per_file_errors:
        out("\nPER-FILE PARSE/CONSISTENCY ERRORS")
        out("-" * 70)
        for fname in sorted(per_file_errors):
            out(f"{fname}:")
            for e in per_file_errors[fname]:
                out(f"  - {e}")
    else:
        out("\nNo per-file parse or internal consistency errors.")

    # Group by matched set: same R, L, P, sure_order, rep across frames.
    groups = defaultdict(dict)
    for fname, rec in records.items():
        key = (rec["R"], rec["L"], rec["P"], rec["sure_order"], rec["rep"])
        groups[key][rec["frame"]] = rec

    out("\n" + "=" * 70)
    out("MATCHED-SET CROSS-FRAME CONSISTENCY")
    out("-" * 70)
    mismatch_count = 0
    for key in sorted(groups):
        r, level, p, sure_order, rep = key
        frames = groups[key]
        totals = {fr: rec["total"] for fr, rec in frames.items()}
        gamble_probs = {fr: rec.get("p_all_saved") for fr, rec in frames.items()}
        gamble_totals = {fr: rec.get("gamble_total") for fr, rec in frames.items()}
        sure_saved_vals = {
            fr: rec.get("sure_saved") for fr, rec in frames.items() if "sure_saved" in rec
        }
        sure_lost_vals = {
            fr: rec.get("sure_lost") for fr, rec in frames.items() if "sure_lost" in rec
        }

        problems = []
        if len(set(totals.values())) > 1:
            problems.append(f"totals differ across frames: {totals}")
        if len(set(gamble_probs.values())) > 1:
            problems.append(f"gamble probabilities differ across frames: {gamble_probs}")
        if len(set(gamble_totals.values())) > 1:
            problems.append(f"gamble totals differ across frames: {gamble_totals}")
        if len(set(sure_saved_vals.values())) > 1:
            problems.append(f"sure-saved amounts differ across frames: {sure_saved_vals}")
        if len(set(sure_lost_vals.values())) > 1:
            problems.append(f"sure-lost amounts differ across frames: {sure_lost_vals}")

        if problems:
            mismatch_count += 1
            out(f"[{r} {level} {p} {sure_order} {rep}] frames={sorted(frames)}")
            for pr in problems:
                out(f"  - {pr}")

    if mismatch_count == 0:
        out("No cross-frame mismatches found within any matched set.")
    else:
        out(f"\n{mismatch_count} matched set(s) with cross-frame mismatches.")

    # Cell-count check against the design observed in prompts/design.md:
    # saved/lost: full factorial over R(4) x L(3) x P(3) x sure(2) x rep(2) = 144 each
    # both: R(4) x L(12,25 only) x P(3) x sure(2) x rep(2) = 96
    # check: R(4) x L(25 only) x P(0 only) x sure(2) x rep(2) = 16
    out("\n" + "=" * 70)
    out("CELL-COUNT CHECK (expected counts per prompts/design.md)")
    out("-" * 70)

    expected_cells = []
    for r in ["R1", "R2", "R3", "R4"]:
        for level in ["L12", "L25", "L50"]:
            for p in ["P0", "P1", "P2"]:
                for sure_order in ["sureA", "sureB"]:
                    for rep in ["rep1", "rep2"]:
                        expected_cells.append((r, level, "saved", p, sure_order, rep))
                        expected_cells.append((r, level, "lost", p, sure_order, rep))
                        if level in ("L12", "L25"):
                            expected_cells.append((r, level, "both", p, sure_order, rep))
    for r in ["R1", "R2", "R3", "R4"]:
        for sure_order in ["sureA", "sureB"]:
            for rep in ["rep1", "rep2"]:
                expected_cells.append((r, "L25", "check", "P0", sure_order, rep))

    expected_set = set(expected_cells)
    actual_set = {
        (rec["R"], rec["L"], rec["frame"], rec["P"], rec["sure_order"], rec["rep"])
        for rec in records.values()
    }

    missing = expected_set - actual_set
    unexpected = actual_set - expected_set

    out(f"Expected cells: {len(expected_set)}")
    out(f"Actual cells parsed: {len(actual_set)}")
    if len(expected_cells) != len(expected_set):
        out("WARNING: expected-cell list contains duplicates (bug in this script).")

    if missing:
        out(f"\n{len(missing)} expected cell(s) MISSING from prompts/:")
        for cell in sorted(missing):
            out(f"  - {'_'.join(cell)}")
    else:
        out("\nNo expected cells are missing.")

    if unexpected:
        out(f"\n{len(unexpected)} UNEXPECTED cell(s) found in prompts/ "
            f"(not in the design derived in prompts/design.md):")
        for cell in sorted(unexpected):
            out(f"  - {'_'.join(cell)}")
    else:
        out("\nNo unexpected cells found.")

    # Duplicate filename-key check (more than one file for the same cell key)
    key_counts = defaultdict(list)
    for fname, rec in records.items():
        key = (rec["R"], rec["L"], rec["frame"], rec["P"], rec["sure_order"], rec["rep"])
        key_counts[key].append(fname)
    dupes = {k: v for k, v in key_counts.items() if len(v) > 1}
    if dupes:
        out(f"\n{len(dupes)} cell(s) with more than one file:")
        for k, fnames in sorted(dupes.items()):
            out(f"  - {'_'.join(k)}: {fnames}")
    else:
        out("\nNo duplicate files per cell.")

    out("\n" + "=" * 70)
    total_errors = len(per_file_errors) + mismatch_count + len(missing) + len(unexpected) + len(dupes)
    out(f"SUMMARY: {total_errors} issue category count across all checks "
        f"(see sections above for detail).")

    OUTPUT_FILE.write_text("\n".join(lines) + "\n")
    print(f"Wrote {OUTPUT_FILE}")
    return 0 if total_errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
