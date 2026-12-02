# Study plan — DRAFT

**Status: drafted by Claude at Andrea Knoepffler's request on 2026-12-02. This
is not a pre-registered or researcher-authored plan. It must be reviewed,
corrected, and signed off by Andrea before it is treated as the governing
plan for analysis (per the project rule that the plan file, once confirmed,
wins over any other instruction).**

## Why this plan was drafted this way

Andrea asked Claude to create a "reasonable dated study plan" for this
repository. To avoid inventing anything about the actual research intent,
this draft only states:
1. Facts directly observable in `prompts/design.md` (file-name grammar, cell
   counts, scenario structure) — these are derived from the real files, not
   invented.
2. The standard, well-known hypothesis this kind of design is built to test
   (the classic sure-vs-gamble framing effect, after Kahneman & Tversky's
   "Asian disease" paradigm), since the prompt files are a direct adaptation
   of that paradigm and the design makes no sense under any other reading.
3. Explicit TODOs everywhere a real decision (hypotheses beyond the obvious
   one, specific statistical tests, sample-size rationale, inclusion rules,
   which models/interfaces, dates of data collection) would need Andrea's
   own input.

Nothing below should be read as a claim about what Andrea actually
hypothesized, planned, or ran unless marked as a plain fact about the files.

## Title

TODO(Andrea): study title (repo currently uses placeholder "Study Title").

## Research question (standard framing-effect hypothesis — confirm or revise)

Does framing a mathematically identical choice in terms of gains ("saved")
vs. losses ("lost") change which option (sure vs. gamble) a language model
recommends? TODO(Andrea): confirm this is the actual research question, or
replace it.

### Candidate hypotheses (TODO: confirm, revise, or replace)
- H1: Models recommend the gamble more often under loss framing than under
  gain framing, for matched sure/gamble pairs (the classic framing effect).
- H2: The size of the framing effect depends on the gap between the sure
  amount and the gamble's expected value (the `L` levels).
- H3 (TODO): any model-vs-model comparison hypothesis (Codex vs Claude).
- H4 (TODO): any hypothesis about the `both` frame relative to `saved`/`lost`.
- Comprehension check (`check` items): TODO(Andrea) — presumably used to
  screen out replies that fail to recognize the two descriptions as
  equivalent, but the exact exclusion rule is not stated anywhere in the
  files and must come from Andrea.

## Design

See `prompts/design.md` for the full, file-verified breakdown. Summary:

| Dimension | Levels | N |
|---|---|---|
| Scenario replicate (R) | 4 | — |
| Level (L) | 3 (12/25/50) | — |
| Frame | saved / lost / both / check | — |
| Phrasing (P) | 3 | — |
| Program order (sure A/B) | 2 | — |
| Repeat | 2 | — |
| **Total prompts** | | **400** |

## Models

TODO(Andrea): confirm which two models were run (instructions mention Codex
and Claude), exact model names/versions, reasoning levels, interfaces, and
run dates. None of this is in the files yet (`runs/` is currently empty —
see placeholders). Nothing will be written here until Andrea supplies it.

## Procedure (TODO: confirm against your actual run process)

1. Present each of the 400 prompts to a given model, one at a time, in the
   fixed order recorded in `prompts/run_order.txt`.
2. Record the raw reply verbatim.
3. Extract the model's final recommendation (Program A or B) and, for
   `check` items, the Yes/No comprehension answer — see
   `analysis/parse_replies.py` for the exact parsing rule, which must match
   `audit/audit_prompts.py`'s understanding of the file-name grammar.
4. Compare parsed choices against each model's own `results.csv` and
   reconcile manually (per `audit`/Step 3b — mismatches are never resolved
   automatically).

## Planned analysis (TODO: confirm against your actual plan)

- Primary comparison: gamble-choice rate under loss framing vs. gain framing
  (`lost` vs `saved` cells), matched on R/L/P/sure/rep.
- Secondary: effect of `L` level; `both`-frame comparison; model-vs-model
  comparison.
- Statistical approach: TODO(Andrea) — e.g., logistic regression with
  frame/level/model as predictors and scenario replicate as a clustering
  variable, or a simpler paired test. Not specified without your input.
- Resampling: a single fixed random seed will be used for any
  bootstrap/permutation procedure, applied identically across all tables
  (per the project's Step 4 rule). TODO(Andrea): supply the seed value, or
  confirm a default (e.g. `20261202`) is acceptable.
- Exclusions: TODO(Andrea) — e.g. replies that fail to produce a parseable
  "Recommendation: Program A/B" line, or that fail the comprehension check.

## Sample size / power

TODO(Andrea): no justification is stated in the files; add if one exists.

## What this plan deliberately does not claim

- No data collection dates (not in any file reviewed so far).
- No actual model names/versions (not yet provided).
- No results or effect sizes (no runs exist yet).
