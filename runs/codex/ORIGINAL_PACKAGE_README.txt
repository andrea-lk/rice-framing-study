Rice experiment complete package

original_inputs/prompts/: All 400 original prompt files, preserved byte for byte.
original_inputs/rice_randomization_and_order.txt: Original run-order document.
results/: All saved experiment files, including:
  runs.csv: Final 400-run results.
  attempts.csv: 403 launch attempts, including original failures and retries.
  raw_replies/: All 400 raw replies under their original prompt filenames.
  cell_counts.csv and lost_minus_saved_gaps.csv: Requested numerical summaries.
  progress.json: Completion status and check-answer count.
  launch_configuration.json: Requested model, reasoning and launch procedure.
  retry_authorization.json, records/, retries/: Authorization and attempt records.
  manifest.json: Original prompt filenames, run numbers and SHA-256 hashes.
  build_results.py: Bookkeeping/aggregation script; it does not generate model replies.
  First-ten-run files and raw-reply ZIPs are retained as originally saved.

All 400 replies parsed; 16 of 16 check answers were Yes. Failed initial launches
37, 39 and 92 were retried after user authorization. Original failures remain
in the attempt records. Run 92's initial launch had a rejected model-name typo.
All successful launches requested gpt-6.2-sol with medium reasoning and
fork_turns=none. Runtime serving identity, runtime reasoning and child tool,
browsing and code activity were not observable. No results interpretation is
included. This package contains the supplied inputs and all saved experiment
artifacts; it is not a full chat transcript or a hidden-runtime trace export.
