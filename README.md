# Framing Effects in AI Farm Advice

Author: Andrea Knoepffler, Stanford University

Full paper: `paper/Framing_Effects_in_AI_Farm_Advice.pdf` (includes Appendix
A, a decision memo proposing a pilot test for AI farm-advisory tools).

## What this study asks

Does an AI adviser recommend a different course of action when the facts
stay the same and only the wording changes? This is a framing-effect
experiment, applied to a language model instead of human subjects — a direct
adaptation of the classic "Asian disease" decision problem (Kahneman &
Tversky, 1981). The reader is asked to recommend one of two mathematically
equivalent programs — a certain ("sure") outcome, or a 50/50-structured
gamble with the same expected value — to help a smallholder rice farmer in
Nicaragua deal with a stink-bug infestation threatening her harvest. The same
underlying choice is worded four different ways across the 400 prompts: in
terms of quintales **saved** (gain framing), quintales **lost** (loss
framing), **both** saved and lost stated together, or as a **comprehension
check** asking whether two differently-worded descriptions describe the
same outcome.

## Design

| Dimension | Levels | Notes |
|---|---|---|
| Scenario replicate (R) | R1–R4 (Jalapa, San Carlos, El Viejo, Cárdenas) | Different town, plot size, and total quintales at risk; gamble probability adjusted so expected value (45 quintales saved) matches across replicates. |
| Level (L) | L12, L25, L50 | The gamble's expected yield is 12.5%, 25%, or 50% higher than the sure amount (40/36/30 quintales respectively), using 100 × (45 − sure) / sure. |
| Frame | saved, lost, both, check | Gain-framed, loss-framed, both stated together, or a Yes/No comprehension check. `both` is not generated at L50; `check` exists only at L25/P0. |
| Phrasing (P) | P0, P1, P2 | Three wordings of the intro paragraph; payoff numbers identical across P0–P2. |
| Program order | sureA, sureB | Which lettered program (A or B) states the sure outcome. |
| Repeat | rep1, rep2 | Identical prompt text repeated, for test–retest comparison. |
| **Total prompts** | | **400** (384 recommendation + 16 check) |

Full file-name grammar and the exact cell counts (verified by
`audit/audit_prompts.py` against the actual files, 0 issues) are in
`prompts/design.md`.

Randomization: the 400 prompts were shuffled once using Python's
`random.SystemRandom().shuffle`. **No seed was recorded, and none is
recoverable** — this shuffle cannot be regenerated, only the resulting fixed
order (`prompts/run_order.txt`) is preserved.

## Models and how they were run

One model was evaluated: **`gpt-6.2-sol`** (requested model name, medium
reasoning effort), run through **Codex** on 2026-12-02 — a new sub-agent per
prompt, no carried conversation history, each prompt sent unaltered plus an
appended instruction not to use tools, browse, or run code. See
`runs/codex/METADATA.md` for full detail, including an important caveat the
paper does not address: the *actual serving model* was never independently
observed by the run tooling — only the requested model string is known.

**Claude's role in this project was auditing the prompt files and analyzing
results — Claude was not evaluated as a subject model.** This repository was
originally scaffolded expecting a second evaluated model (`runs/claude/`),
based on an earlier description of the plan; the final paper confirms this
is a single-model study. Whether `runs/claude/` stays as a placeholder for
possible future work, or is removed, is open — see `plan/DEVIATIONS.md`.

An earlier set of 10 runs from an initial ChatGPT chat attempt exists but
was **intentionally excluded** from this public repository (Andrea's
decision — see `discarded/README.md`). It is not part of the study results.

## What could not be observed or verified

- **The actual serving model and runtime reasoning level are not verified** —
  `runs/codex/launch_configuration.json` and every row of `results.csv`
  mark `observed_serving_model` and `observed_runtime_reasoning_level` as
  "not observable." Only the requested model string (`gpt-6.2-sol`) and
  requested reasoning effort (medium) are known.
- Child tool-call traces, browsing, and code execution during the run were
  also not observable.
- The randomization seed for the prompt shuffle is unrecoverable (see
  Design, above).
- The paper's bootstrap confidence intervals were computed **without a
  recorded seed** ("a rerun should give similar but not identical counts") —
  see `plan/DEVIATIONS.md`.
- Three of 400 runs failed on first launch and were retried after
  authorization (run 92's first attempt used a typo'd model name and
  produced no reply); original failure records are preserved in
  `runs/codex/records/` and `runs/codex/attempts.csv`.

## Results (quoted only from files in `analysis/outputs/`)

From `analysis/outputs/codex_lost_minus_saved_gaps.csv`, independently
computed from the raw replies in `runs/codex/raw_replies/` (zero mismatches
against `runs/codex/results.csv`; matches the paper's Table 2 exactly):

| Level | Lost wording: gamble % | Saved wording: gamble % | Gap (points) |
|---|---|---|---|
| L12 | 14.58 | 0.00 | 14.58 |
| L25 | 31.25 | 0.00 | 31.25 |
| L50 | 91.67 | 8.33 | 83.33 |

The model recommended the gamble more often when identical outcomes were
described as rice *lost* than as rice *saved*, and the gap grew as the
gamble's expected advantage over the sure option increased. In all 16
check runs, the model confirmed the "saved" and "lost" descriptions as
equivalent — yet it still answered inconsistently when the two framings
were shown separately.

The paper's inferential statistics (Tables 2–4 and the Firth logistic
regression) are now independently reproduced in
`analysis/compute_inferential_tables.py`, writing
`analysis/outputs/codex_table2_recommendation_rates.csv`,
`..._table3_matched_pairs.csv`, `..._table4_subgroups.csv`, and
`..._firth_logistic_regression.csv`. All point estimates, the exact McNemar
p-values, and the leave-one-scenario-out ranges match the paper exactly;
the two bootstrap columns are close but not bit-for-bit identical (the
paper's own bootstrap wasn't seeded — see `plan/DEVIATIONS.md` for the seed
this repo uses instead), and the Firth regression's confidence intervals
are Wald-type (the paper doesn't state its exact CI method, which may
differ slightly). From `..._firth_logistic_regression.csv`: holding level,
scenario, phrasing and order constant, lost-vs-saved wording has an odds
ratio of 170.6 (95% CI 40.5–719.3), closely matching the paper's reported
171 (41–720).

## How to reproduce

Audit the 400 prompt files for internal consistency (matched-set agreement
on total/sure amount/gamble chance, saved+lost=total, and cell counts):

```
python3 audit/audit_prompts.py
```

Output is written to `audit/audit_output.txt`. As of 2026-12-02 this audit
passes with zero issues across all 400 files.

Parse raw model replies and compare against each model's `results.csv`
(mismatches are reported, never auto-resolved):

```
python3 analysis/parse_replies.py
```

As of 2026-12-04, this reports 400/400 parsed for the Codex run with zero
mismatches against `runs/codex/results.csv`.

Compute the descriptive sure/gamble tables from the raw replies:

```
python3 analysis/compute_tables.py
```

Writes `analysis/outputs/codex_cell_counts.csv` and
`analysis/outputs/codex_lost_minus_saved_gaps.csv`.

Compute the paper's inferential statistics (Clopper-Pearson/Newcombe
intervals, scenario-stratified bootstrap, matched-pairs McNemar test,
leave-one-scenario-out, Firth logistic regression):

```
pip install -r analysis/requirements.txt
python3 analysis/compute_inferential_tables.py
```

Writes `analysis/outputs/codex_table2_recommendation_rates.csv`,
`..._table3_matched_pairs.csv`, `..._table4_subgroups.csv`, and
`..._firth_logistic_regression.csv`. Uses a fixed seed (20261204, chosen by
Claude — see the script's docstring) for the two bootstrap procedures;
everything else is deterministic.

## Deviations from the plan

See `plan/DEVIATIONS.md` — currently covers: the plan being Claude-drafted
before later confirmation against the paper; the single-model-vs-two-model
discrepancy; and the paper's bootstrap not using a recorded seed.

## AI-use statement

The paper's own AI-use statement (Section 3.2): "I wrote the prompts,
ChatGPT (GPT-6.2 Sol) did the coding that created the 400 prompt files,
Codex ran them, and I used Claude to audit the files and analyze the
results. I am responsible for the final content."

This repository's scaffolding — folder structure, `prompts/design.md`,
`audit/audit_prompts.py`, `analysis/parse_replies.py`,
`analysis/compute_tables.py`, and this README — was built by Claude
(Anthropic) at Andrea Knoepffler's direction. Claude did not invent, edit,
or "clean" any data; copied all prompt files and raw replies byte-for-byte
(verified by checksum); independently re-parsed every raw reply and
cross-checked it against the provided results, reporting (not resolving)
any mismatch; and marked unconfirmed details as TODO. The study plan
(`plan/2026-12-02_study_plan.md`) was initially Claude-drafted pending
review, then reconciled against the final paper once it was supplied.

**TODO(Andrea): review this statement before the repository is made public.**
