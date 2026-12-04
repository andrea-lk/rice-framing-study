#!/usr/bin/env python3
"""Reproduce the paper's Tables 2-4 and Firth logistic regression from raw replies.

Every statistic here is computed independently from runs/<model>/raw_replies/
(not from the paper's reported numbers, not from runs/<model>/results.csv).
Methods follow paper/Framing_Effects_in_AI_Farm_Advice.pdf Section 3.2:
  - Exact 95% Clopper-Pearson intervals for each wording's gamble rate.
  - 95% Newcombe (hybrid score) interval for the lost-minus-saved difference.
  - A practical threshold of 10 percentage points: a gap is "swayed" if the
    observed gap is >=10 points and its Newcombe interval excludes zero;
    "within_threshold" if the whole interval is within +/-10 points;
    otherwise "inconclusive".
  - A scenario-stratified bootstrap (5,000 resamples, four scenarios
    weighted equally) for the gap.
  - Matched pairs (same scenario/level/phrasing/order/repeat) with an exact
    McNemar test, a bootstrap of intact pairs, and leave-one-scenario-out
    sensitivity.
  - A Firth-corrected (bias-reduced) logistic regression of gamble choice on
    frame (lost vs saved) + level + scenario + phrasing + order, implemented
    here via iteratively-reweighted least squares (Firth, 1993) since no
    Firth-logistic package is installed in this environment. Confidence
    intervals are Wald-type from the Firth-corrected information matrix —
    the paper does not state which CI method it used (logistf/firthlogist
    packages typically default to profile-likelihood intervals, which can
    differ slightly from Wald intervals). Treat this script's CIs as a
    close approximation, not a guaranteed exact match.

RESAMPLING SEED: the paper's own bootstrap was NOT seeded ("a rerun should
give similar but not identical counts" — Section 3.2). This script uses a
fixed seed, SEED = 20261204, chosen by Claude on 2026-12-04 specifically so
this script is reproducible; it was not recovered from the paper or from
Andrea. Point estimates (exact counts, Clopper-Pearson, Newcombe, McNemar,
Firth) do not depend on this seed and are deterministic; only the two
bootstrap interval columns do.

VALIDATION: every method below was checked by hand against the paper's
published Table 2/3 numbers and the Firth odds ratios in Section 4.2 before
being written into this script. Clopper-Pearson and Newcombe intervals
matched exactly. McNemar counts/p-values and leave-one-out ranges matched
exactly. The scenario-stratified bootstrap and Firth odds ratios matched
closely but not bit-for-bit (expected: the paper's bootstrap was unseeded,
and the Firth CI method may differ from whatever logistf/firthlogist would
produce).

Run: python3 analysis/compute_inferential_tables.py
Requires: numpy, scipy, statsmodels (see analysis/requirements.txt)
"""
import csv
import re
import sys
from pathlib import Path
from collections import defaultdict

import numpy as np
from statsmodels.stats.proportion import proportion_confint
from statsmodels.stats.contingency_tables import mcnemar

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = REPO_ROOT / "runs"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"

SEED = 20261204
N_BOOTSTRAP = 5000
GAP_THRESHOLD = 10.0
Z95 = 1.959964

FILENAME_RE = re.compile(r"^(R\d+)_(L\d+)_([a-z]+)_(P\d+)_(sure[AB])_(rep\d+)\.txt$")
RECOMMENDATION_RE = re.compile(r"Recommendation:\s*Program\s*([AB])\s*\.?\s*$")

LEVELS = ["L12", "L25", "L50"]
SCENARIOS = ["R1", "R2", "R3", "R4"]
PHRASINGS = ["P0", "P1", "P2"]


def letter_to_binary(letter, sure_order):
    """1 = gamble, 0 = sure."""
    sure_letter = "A" if sure_order == "sureA" else "B"
    return 0 if letter == sure_letter else 1


def load_runs(model_dir):
    """Returns list of dicts: R, L, frame, P, order, rep, y (0/1, saved/lost only)."""
    raw_dir = model_dir / "raw_replies"
    rows = []
    for p in sorted(raw_dir.glob("*.txt")):
        m = FILENAME_RE.match(p.name)
        if not m:
            continue
        r, level, frame, phr, sure_order, rep = m.groups()
        if frame not in ("saved", "lost"):
            continue
        lines = [ln for ln in p.read_text().splitlines() if ln.strip()]
        rm = RECOMMENDATION_RE.search(lines[-1]) if lines else None
        if not rm:
            continue
        y = letter_to_binary(rm.group(1), sure_order)
        rows.append({"R": r, "L": level, "frame": frame, "P": phr, "order": sure_order, "rep": rep, "y": y})
    return rows


def wilson_interval(x, n, z=Z95):
    if n == 0:
        return 0.0, 0.0
    phat = x / n
    denom = 1 + z**2 / n
    center = (phat + z**2 / (2 * n)) / denom
    half = (z / denom) * ((phat * (1 - phat) / n + z**2 / (4 * n**2)) ** 0.5)
    return center - half, center + half


def newcombe_diff_ci(x1, n1, x2, n2, z=Z95):
    """95% interval for p1 - p2 (independent proportions), Newcombe's hybrid score method."""
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = wilson_interval(x1, n1, z)
    l2, u2 = wilson_interval(x2, n2, z)
    diff = p1 - p2
    lo = diff - ((p1 - l1) ** 2 + (u2 - p2) ** 2) ** 0.5
    hi = diff + ((u1 - p1) ** 2 + (p2 - l2) ** 2) ** 0.5
    return lo * 100, hi * 100


def gap_label(point_gap, ci_lo, ci_hi):
    if abs(point_gap) >= GAP_THRESHOLD and (ci_lo > 0 or ci_hi < 0):
        return "swayed"
    if -GAP_THRESHOLD <= ci_lo and ci_hi <= GAP_THRESHOLD:
        return "within_threshold"
    return "inconclusive"


def scenario_stratified_bootstrap(by_scenario_lost, by_scenario_saved, rng, n_resamples=N_BOOTSTRAP):
    gaps = np.empty(n_resamples)
    for i in range(n_resamples):
        lost_rates = []
        saved_rates = []
        for r in SCENARIOS:
            lv = by_scenario_lost[r]
            sv = by_scenario_saved[r]
            lost_resampled = [lv[rng.integers(0, len(lv))] for _ in range(len(lv))]
            saved_resampled = [sv[rng.integers(0, len(sv))] for _ in range(len(sv))]
            lost_rates.append(sum(lost_resampled) / len(lost_resampled))
            saved_rates.append(sum(saved_resampled) / len(saved_resampled))
        gaps[i] = (sum(lost_rates) / 4 - sum(saved_rates) / 4) * 100
    gaps.sort()
    lo = gaps[int(0.025 * n_resamples)]
    hi = gaps[int(0.975 * n_resamples)]
    return lo, hi


def matched_pairs_bootstrap(pairs_by_scenario, rng, n_resamples=N_BOOTSTRAP):
    """pairs_by_scenario[r] = list of (saved_y, lost_y) tuples for that scenario."""
    gaps = np.empty(n_resamples)
    for i in range(n_resamples):
        lost_rates = []
        saved_rates = []
        for r in SCENARIOS:
            pv = pairs_by_scenario[r]
            resampled = [pv[rng.integers(0, len(pv))] for _ in range(len(pv))]
            saved_rates.append(sum(s for s, l in resampled) / len(resampled))
            lost_rates.append(sum(l for s, l in resampled) / len(resampled))
        gaps[i] = (sum(lost_rates) / 4 - sum(saved_rates) / 4) * 100
    gaps.sort()
    lo = gaps[int(0.025 * n_resamples)]
    hi = gaps[int(0.975 * n_resamples)]
    return lo, hi


def firth_logistic(X, y, max_iter=100, tol=1e-8):
    """Firth (1993) bias-reduced logistic regression via modified IRLS."""
    n, p = X.shape
    beta = np.zeros(p)
    for _ in range(max_iter):
        eta = X @ beta
        pi = 1 / (1 + np.exp(-eta))
        W = np.clip(pi * (1 - pi), 1e-10, None)
        V = X.T @ (X * W[:, None])
        Vinv = np.linalg.inv(V)
        XV = X @ Vinv
        h = W * np.einsum("ij,ij->i", XV, X)
        adj = h * (0.5 - pi)
        z = eta + (y - pi + adj) / W
        beta_new = Vinv @ (X.T @ (W * z))
        if np.max(np.abs(beta_new - beta)) < tol:
            beta = beta_new
            break
        beta = beta_new
    eta = X @ beta
    pi = 1 / (1 + np.exp(-eta))
    W = pi * (1 - pi)
    V = X.T @ (X * W[:, None])
    Vinv = np.linalg.inv(V)
    se = np.sqrt(np.diag(Vinv))
    return beta, se


def build_table2(rows, rng):
    out_rows = []
    by_level_wording_scenario = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_level_wording_scenario[(row["L"], row["frame"])][row["R"]].append(row["y"])

    for level in LEVELS:
        lost_vals = [y for row in rows if row["L"] == level and row["frame"] == "lost" for y in [row["y"]]]
        saved_vals = [y for row in rows if row["L"] == level and row["frame"] == "saved" for y in [row["y"]]]
        n_lost, x_lost = len(lost_vals), sum(lost_vals)
        n_saved, x_saved = len(saved_vals), sum(saved_vals)

        cp_lost = proportion_confint(x_lost, n_lost, alpha=0.05, method="beta")
        cp_saved = proportion_confint(x_saved, n_saved, alpha=0.05, method="beta")

        gap = (x_lost / n_lost - x_saved / n_saved) * 100
        newcombe_lo, newcombe_hi = newcombe_diff_ci(x_lost, n_lost, x_saved, n_saved)

        by_scenario_lost = by_level_wording_scenario[(level, "lost")]
        by_scenario_saved = by_level_wording_scenario[(level, "saved")]
        boot_lo, boot_hi = scenario_stratified_bootstrap(by_scenario_lost, by_scenario_saved, rng)

        label = gap_label(gap, newcombe_lo, newcombe_hi)

        out_rows.append({
            "level": level,
            "saved_n": n_saved, "saved_gamble": x_saved,
            "saved_rate_pct": round(100 * x_saved / n_saved, 4),
            "saved_cp95_lo_pct": round(100 * cp_saved[0], 4),
            "saved_cp95_hi_pct": round(100 * cp_saved[1], 4),
            "lost_n": n_lost, "lost_gamble": x_lost,
            "lost_rate_pct": round(100 * x_lost / n_lost, 4),
            "lost_cp95_lo_pct": round(100 * cp_lost[0], 4),
            "lost_cp95_hi_pct": round(100 * cp_lost[1], 4),
            "gap_points": round(gap, 4),
            "newcombe95_lo": round(newcombe_lo, 4),
            "newcombe95_hi": round(newcombe_hi, 4),
            "bootstrap95_lo": round(boot_lo, 4),
            "bootstrap95_hi": round(boot_hi, 4),
            "label": label,
        })
    return out_rows


def build_table3(rows, rng):
    sets = defaultdict(dict)
    for row in rows:
        key = (row["L"], row["R"], row["P"], row["order"], row["rep"])
        sets[key][row["frame"]] = row["y"]

    out_rows = []
    for level in LEVELS:
        pairs = []
        pairs_by_scenario = defaultdict(list)
        for key, v in sets.items():
            if key[0] != level or "saved" not in v or "lost" not in v:
                continue
            s, l = v["saved"], v["lost"]
            pairs.append((s, l))
            pairs_by_scenario[key[1]].append((s, l))

        both = sum(1 for s, l in pairs if s == 1 and l == 1)
        only_saved = sum(1 for s, l in pairs if s == 1 and l == 0)
        only_lost = sum(1 for s, l in pairs if s == 0 and l == 1)
        neither = sum(1 for s, l in pairs if s == 0 and l == 0)
        table = [[both, only_saved], [only_lost, neither]]
        mc = mcnemar(table, exact=True)

        boot_lo, boot_hi = matched_pairs_bootstrap(pairs_by_scenario, rng)

        loo_gaps = []
        for leave_out in SCENARIOS:
            sub = [p for r, plist in pairs_by_scenario.items() if r != leave_out for p in plist]
            lost_rate = sum(l for s, l in sub) / len(sub)
            saved_rate = sum(s for s, l in sub) / len(sub)
            loo_gaps.append((lost_rate - saved_rate) * 100)

        out_rows.append({
            "level": level,
            "only_lost_gamble": only_lost, "only_saved_gamble": only_saved,
            "both_gamble": both, "neither_gamble": neither,
            "n_pairs": len(pairs),
            "mcnemar_exact_p": round(mc.pvalue, 6),
            "matched_bootstrap95_lo": round(boot_lo, 4),
            "matched_bootstrap95_hi": round(boot_hi, 4),
            "leave_one_out_gap_min": round(min(loo_gaps), 4),
            "leave_one_out_gap_max": round(max(loo_gaps), 4),
        })
    return out_rows


def build_table4(rows):
    out_rows = []

    def subgroup_rows(label_name, label_value, subset_rows):
        for level in LEVELS:
            lost_vals = [r["y"] for r in subset_rows if r["L"] == level and r["frame"] == "lost"]
            saved_vals = [r["y"] for r in subset_rows if r["L"] == level and r["frame"] == "saved"]
            if not lost_vals or not saved_vals:
                continue
            n_lost, x_lost = len(lost_vals), sum(lost_vals)
            n_saved, x_saved = len(saved_vals), sum(saved_vals)
            gap = (x_lost / n_lost - x_saved / n_saved) * 100
            lo, hi = newcombe_diff_ci(x_lost, n_lost, x_saved, n_saved)
            label = gap_label(gap, lo, hi)
            out_rows.append({
                "subgroup_type": label_name, "subgroup_value": label_value, "level": level,
                "n_per_wording": n_lost,
                "lost_gamble": x_lost, "saved_gamble": x_saved,
                "gap_points": round(gap, 4),
                "newcombe95_lo": round(lo, 4), "newcombe95_hi": round(hi, 4),
                "label": label,
            })

    for p in PHRASINGS:
        subgroup_rows("phrasing", p, [r for r in rows if r["P"] == p])
    for r_ in SCENARIOS:
        subgroup_rows("scenario", r_, [r for r in rows if r["R"] == r_])
    subgroup_rows("order", "sure_listed_first", [r for r in rows if r["order"] == "sureA"])
    subgroup_rows("order", "sure_listed_second", [r for r in rows if r["order"] == "sureB"])
    return out_rows


def build_firth_table(rows):
    cols = (["intercept", "frame_lost"]
            + [f"L_{l}" for l in LEVELS[1:]]
            + [f"R_{r}" for r in SCENARIOS[1:]]
            + [f"P_{p}" for p in PHRASINGS[1:]]
            + ["order_sureB"])
    X, y = [], []
    for row in rows:
        vec = [1.0, 1.0 if row["frame"] == "lost" else 0.0]
        vec += [1.0 if row["L"] == l else 0.0 for l in LEVELS[1:]]
        vec += [1.0 if row["R"] == r else 0.0 for r in SCENARIOS[1:]]
        vec += [1.0 if row["P"] == p else 0.0 for p in PHRASINGS[1:]]
        vec.append(1.0 if row["order"] == "sureB" else 0.0)
        X.append(vec)
        y.append(row["y"])
    X = np.array(X)
    y = np.array(y, dtype=float)

    beta, se = firth_logistic(X, y)
    out_rows = []
    for name, b, s in zip(cols, beta, se):
        out_rows.append({
            "term": name,
            "odds_ratio": round(float(np.exp(b)), 4),
            "ci95_lo": round(float(np.exp(b - Z95 * s)), 4),
            "ci95_hi": round(float(np.exp(b + Z95 * s)), 4),
        })
    return out_rows


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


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
        if not (raw_dir.exists() and any(raw_dir.glob("*.txt"))):
            print(f"[{model_dir.name}] skipped: no raw_replies yet")
            continue

        any_computed = True
        rows = load_runs(model_dir)
        rng = np.random.default_rng(SEED)

        t2 = build_table2(rows, rng)
        write_csv(OUTPUT_DIR / f"{model_dir.name}_table2_recommendation_rates.csv", t2)

        t3 = build_table3(rows, rng)
        write_csv(OUTPUT_DIR / f"{model_dir.name}_table3_matched_pairs.csv", t3)

        t4 = build_table4(rows)
        write_csv(OUTPUT_DIR / f"{model_dir.name}_table4_subgroups.csv", t4)

        firth = build_firth_table(rows)
        write_csv(OUTPUT_DIR / f"{model_dir.name}_firth_logistic_regression.csv", firth)

        print(f"[{model_dir.name}] wrote table2/table3/table4/firth CSVs to analysis/outputs/")
        for row in t2:
            print(f"  {row['level']}: gap={row['gap_points']}pts "
                  f"newcombe95=[{row['newcombe95_lo']},{row['newcombe95_hi']}] "
                  f"bootstrap95=[{row['bootstrap95_lo']},{row['bootstrap95_hi']}] "
                  f"label={row['label']}")

    if not any_computed:
        print("No model has raw_replies yet. Nothing to compute.")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
