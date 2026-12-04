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
  `runs/claude/` was left in place pending Andrea's confirmation of whether
  it represented possible future work or should be removed. Andrea confirmed
  on 2026-12-04 it can go; `runs/claude/` has been removed from the repo.

- 2026-12-04: The paper's bootstrap analysis (Section 3.2) was run **without
  a recorded random seed** ("a rerun should give similar but not identical
  counts"), which differs from this project's own rule that a fixed seed be
  used for any resampling. `analysis/compute_inferential_tables.py` fixes
  **SEED = 20261204**, chosen by Claude on 2026-12-04 — not recovered from
  the paper or from Andrea, since no seed exists to recover. This seed
  governs only the two bootstrap-interval columns (Table 2's and Table 3's);
  all other statistics (counts, Clopper-Pearson, Newcombe, McNemar,
  leave-one-out, Firth logistic regression) are deterministic.

- 2026-12-04: The paper does not state which confidence-interval method it
  used for the Firth-corrected logistic regression. No Firth-logistic
  package (e.g. `firthlogist`, `logistf`) is installed in this environment,
  so `analysis/compute_inferential_tables.py` implements Firth's (1993)
  bias-reduced estimator directly via iteratively-reweighted least squares,
  with Wald-type confidence intervals from the Firth-corrected information
  matrix. Packages like `logistf`/`firthlogist` typically default to
  profile-likelihood intervals, which can differ slightly from Wald
  intervals, especially with small cell counts (several Table 2 cells are
  0/48 or 4/48 here). The resulting odds ratios matched the paper closely
  (170.6 vs. 171 for lost-vs-saved wording; 1.73 vs. 1.7 for option order)
  but should be treated as a close approximation, not a guaranteed exact
  match to whatever software and CI method the paper actually used.
