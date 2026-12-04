# Deviations from the plan

This file logs any place where the actual data, scripts, or analysis
deviated from `plan/2026-12-02_study_plan.md`, per the project rule that the
plan wins over any other instruction and deviations must be disclosed.

- 2026-12-02: The study plan itself was drafted by Claude (not Andrea) at
  Andrea's request, because no plan file existed yet. It is marked DRAFT
  and contains TODOs for everything that requires Andrea's own knowledge
  (hypotheses beyond the standard framing-effect prediction, models used,
  statistical tests, exclusion rules, seed value). This is a deviation from
  the normal order of operations (plan precedes prompts) and is disclosed
  here rather than hidden.

- 2026-12-04: The final paper confirms this was a **single-model study**
  (`gpt-6.2-sol` via Codex only). Claude's role was auditing/analysis, not
  being evaluated as a subject model. This differs from the repo's original
  scaffolding, which set up `runs/claude/` expecting a second evaluated
  model — see Step 1(d) in the original repo-building instructions, which
  asked for raw replies/results/notes "for each model: Codex and Claude."
  `runs/claude/` is left in place as a placeholder pending Andrea's
  confirmation of whether it represents possible future work or should be
  removed.

- 2026-12-04: The paper's bootstrap analysis (Section 3.2) was run **without
  a recorded random seed** ("a rerun should give similar but not identical
  counts"), which differs from this project's own rule that a fixed seed be
  used for any resampling. The paper's descriptive counts (Table 2) are
  exactly reproduced in `analysis/compute_tables.py` from the raw replies
  (deterministic, no resampling involved) — the inferential statistics
  (confidence intervals, bootstrap, McNemar, Firth logistic regression) are
  not yet reproduced in this repo's `analysis/` scripts, pending Andrea's
  confirmation of a seed to use.
