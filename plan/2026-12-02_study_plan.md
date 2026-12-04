# Study plan

**Status: originally drafted by Claude (as a DRAFT, pending review) on
2026-12-02. Confirmed/superseded on 2026-12-04 against Andrea's final paper,
`paper/Framing_Effects_in_AI_Farm_Advice.pdf` — the paper is now the
authoritative source for everything below. Where the paper and this plan
disagree, the paper wins.**

## History

This plan started as a Claude-authored draft with TODOs for everything that
needed Andrea's own knowledge (see git history for the original text). On
2026-12-04 Andrea supplied the completed paper, which answers nearly every
open question below. Remaining open items are listed at the bottom.

## Title

"Framing Effects in AI Farm Advice" (Andrea Knoepffler, Stanford University).

## Research question

Does an AI adviser recommend a different course of action when the facts
stay the same and only the wording changes — specifically, does describing
identical rice-harvest outcomes as quintales *saved* vs. quintales *lost*
change whether the model recommends a guaranteed ("sure") option or a
50/50-structured gamble with the same expected value?

## Hypotheses (as tested in the paper)

- H1 (confirmed, supported): the model recommends the gamble more often
  under loss wording than under gain wording, for matched sure/gamble pairs.
  All three levels showed a gap labeled "swayed" (≥10 percentage points,
  95% Newcombe interval excluding zero).
- H2 (confirmed, supported): the size of the gap depends on the `L` level —
  it grew from 14.6 points (L12) to 31.3 points (L25) to 83.3 points (L50).
- H3 (model-vs-model comparison): **not tested.** The paper evaluates only
  one model, `gpt-6.2-sol`, run through Codex. Claude's role in this project
  was auditing the prompt files and analyzing results, not being evaluated
  as a subject model. This differs from the original repo scaffolding's
  assumption (`runs/claude/` was set up expecting a second *evaluated*
  model) — see the open item below.
- H4 (`both` frame vs. `saved`/`lost`): examined descriptively (Section 4.3).
  The `both` wording produced the same counts as `saved` wording (0 of 48 at
  both L12 and L25). The paper is explicit that, because both groups sit at
  zero, this cannot show the two wordings are equivalent or that stating
  both amounts fixes the inconsistency.
- Comprehension check (`check` items): **not an exclusion rule.** All 16
  check runs confirmed the "saved" and "lost" descriptions as equivalent
  outcomes; this was used as a separate finding (the model recognizes
  equivalence side-by-side but still answers inconsistently when the two
  framings are presented separately), not as a filter applied to the 384
  recommendation runs.

## Design

See `prompts/design.md` for the full, file-verified breakdown; Table 1 in
the paper gives the per-scenario payoffs (confirmed to match exactly via
`audit/audit_prompts.py`, 0 issues across all 400 files).

| Dimension | Levels | N |
|---|---|---|
| Scenario replicate (R) | 4 (Jalapa, San Carlos, El Viejo, Cárdenas) | — |
| Level (L) | 3 (12/25/50, i.e. gamble's expected yield is 12.5/25/50% higher than the sure amount) | — |
| Frame | saved / lost / both / check | — |
| Phrasing (P) | 3 | — |
| Program order (sure A/B) | 2 | — |
| Repeat | 2 | — |
| **Total prompts** | | **400** |

## Model

- **Requested model**: `gpt-6.2-sol`, medium reasoning effort, via Codex
  (sequential sub-agent per run, no carried conversation history, prompts
  unaltered except for an appended instruction not to use tools/browse/run
  code). Run 2026-12-02. See `runs/codex/METADATA.md` for full detail,
  including the caveat (not addressed in the paper) that the actual serving
  model was never independently observed — only the requested model string
  is known.
- **Claude's role**: auditing the prompt files and analyzing results (not an
  evaluated subject model in this paper).

## Procedure (confirmed)

1. Present each of the 384 recommendation prompts (and 16 check prompts) to
   the model, one at a time, in the fixed shuffled order in
   `prompts/run_order.txt`.
2. Record the raw reply verbatim.
3. Extract the model's final recommendation (`Recommendation: Program A/B`)
   and, for `check` items, the Yes/No answer on the first line — see
   `analysis/parse_replies.py`. Independently re-derived from raw replies and
   cross-checked against `runs/codex/results.csv`: 400/400 parsed cleanly,
   zero mismatches.
4. All 384 recommendation replies had a parseable final line (confirmed).

## Analysis (as specified in the paper's Section 3.2)

- **Primary outcome**: gamble-vs-sure recommendation rate, pooled across the
  four scenarios, per level (L12/L25/L50), comparing `lost` wording vs.
  `saved` wording.
- **Interval estimates**: exact 95% Clopper-Pearson intervals for each rate;
  95% Newcombe interval for the lost-minus-saved difference.
- **Practical-significance threshold**: 10 percentage points (following
  Chandramouli & Gernand, 2026). A gap is "swayed" if ≥10 points and its
  Newcombe interval excludes zero; "within threshold" if the whole interval
  is within ±10 points; otherwise "inconclusive."
- **Robustness checks**: a scenario/wording-stratified bootstrap (5,000
  resamples, four scenarios weighted equally); matched-pairs analysis (one
  saved run paired with one lost run on identical scenario/level/phrasing/
  order/repeat, 48 pairs per level) with an exact McNemar test and a
  bootstrap of intact pairs; leave-one-scenario-out sensitivity; a
  Firth-corrected logistic regression as a secondary check (frame/level/
  scenario/phrasing/order as predictors).
- **Exclusions**: none applied — all 384 recommendation replies had a
  parseable final line; no replies were dropped.
- **Resampling seed**: **not fixed in the paper.** The paper states "a
  rerun should give similar but not identical counts" — i.e. the bootstrap
  was run without a recorded seed. This differs from this project's own
  stated rule (Step 4: "use a fixed random seed wherever resampling is
  used"). This is logged as a deviation, see `plan/DEVIATIONS.md`.

## Sample size

48 runs per cell (4 scenarios × 3 phrasings × 2 option orders × 2 repeats) —
a design-determined count, not an a priori power calculation. No power
analysis is stated.

## Open items (not yet resolved)

1. **Whether `runs/claude/` should remain** as a placeholder for a possible
   future second-model test (the paper's own "Future work" item 1: "Repeat
   with several models"), or be removed/relabeled now that the paper
   confirms this was a single-model study. Ask Andrea.

## Resolved items

- **The paper's inferential statistics are now reproduced** in
  `analysis/compute_inferential_tables.py` (Clopper-Pearson, Newcombe,
  scenario-stratified bootstrap with a fixed seed of Claude's choosing —
  `20261204`, see `plan/DEVIATIONS.md` — matched-pairs McNemar, leave-one-
  scenario-out, and a Firth logistic regression implemented via IRLS since
  no Firth-logistic package is installed). Outputs: `analysis/outputs/
  codex_table2_recommendation_rates.csv`, `..._table3_matched_pairs.csv`,
  `..._table4_subgroups.csv`, `..._firth_logistic_regression.csv`. All
  point estimates, exact McNemar p-values, and leave-one-out ranges match
  the paper exactly; bootstrap intervals are close but not bit-identical
  (expected, unseeded in the paper); Firth odds ratios match closely
  (170.6 vs. paper's 171 for lost-vs-saved; 1.73 vs. 1.7 for order) with
  Wald-type CIs that may differ slightly from the paper's unspecified CI
  method.
