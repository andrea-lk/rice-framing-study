# Codex run

Facts below are drawn directly from `launch_configuration.json`,
`progress.json`, `retry_authorization.json`, and `ORIGINAL_PACKAGE_README.txt`
(all preserved in this folder), cross-checked against the paper
(`paper/Framing_Effects_in_AI_Farm_Advice.pdf`).

- **Requested model**: `gpt-6.2-sol`
- **Requested reasoning effort**: medium
- **Interface**: Codex, sequential execution with a new sub-agent per run,
  `fork_turns: none` (no prior conversation history carried between runs)
- **Additional instruction appended to every prompt**: "Answer as if this
  message were sent to you directly. Do not use tools, do not browse, and
  do not write or run code."
- **Run date**: 2026-12-02, per the timestamps on `launch_configuration.json`
  and `results.csv` inside the original package
- **Launch history**: 403 total launch attempts for 400 runs. Three first-pass
  failures (runs 37, 39, 92), all retried and completed after Andrea's
  authorization ("Redo the ones that fail"). Run 92's first attempt was
  rejected due to an orchestrator typo (`gpt6.2-sol` instead of
  `gpt-6.2-sol`) — no model reply was generated for that attempt. Original
  failure records are preserved in `records/` and `attempts.csv`.
- **Completion**: all 400 runs completed, all 400 replies parsed, 16/16
  check-run answers were "Yes."

## Important caveat not addressed in the paper

`launch_configuration.json` and every row of `results.csv` mark
`observed_serving_model` and `observed_runtime_reasoning_level` as
**"not observable."** Only the *requested* model string (`gpt-6.2-sol`) and
*requested* reasoning effort (medium) are known — there is no independent
confirmation of which model actually generated the replies, or at what
reasoning effort. Child tool-call traces, browsing, and code execution were
also not observable through the returned messages. This is disclosed exactly
as Andrea's own tooling recorded it; it is not a claim that the wrong model
was used, only that the serving identity was never verified.

## What was not copied here (and why)

- `check_answer`/`recommendation` validity was independently re-derived by
  `analysis/parse_replies.py` from the raw replies and cross-checked against
  `results.csv`: 400/400 parsed cleanly, zero mismatches.
- `manifest.json`'s SHA-256 hashes are of the **original prompt files**, not
  the raw replies (confirmed against `prompts/`: all 400 match).
