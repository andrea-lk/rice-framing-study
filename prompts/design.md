# Prompt design (derived from the files themselves)

This document describes only what is observable by parsing the 400 prompt
file names and their contents in this folder. It does not add any
information about intent, hypotheses, or rationale that isn't stated in the
files — those are TODO for Andrea to fill in.

## Scenario

Every prompt is a variant of the same "rice stink bug" framing problem: a
smallholder rice farmer near a Nicaraguan town faces a pest threat to her
harvest, and the reader (as her adviser) must recommend one of two programs
— a certain ("sure") outcome or a 50/50 ("gamble") outcome with the same
expected value.

## File name grammar

`R{1-4}_L{12,25,50}_{frame}_P{0-2}_sure{A,B}_rep{1,2}.txt`

| Field | Values | What it controls (observed) |
|---|---|---|
| `R` | R1, R2, R3, R4 | Scenario replicate: different town, plot size, and total quintales at risk (90 / 75 / 60 / 135 respectively in the R1–R4 examples inspected), with the gamble probability adjusted so the gamble's expected value is matched across replicates. |
| `L` | L12, L25, L50 | Three levels of how far the "sure" amount sits below the gamble's expected value. TODO(Andrea): confirm the exact intended meaning/derivation of the L label (e.g. target % below EV) — not independently verifiable from the files alone. |
| frame | saved, lost, both, check | `saved`: outcomes stated as quintales saved. `lost`: outcomes stated as quintales lost. `both`: outcomes stated with both saved and lost amounts. `check`: a comprehension-check item presenting two descriptions and asking Yes/No whether they describe the same outcomes. |
| `P` | P0, P1, P2 | Three phrasing/wording variants of the scenario's intro paragraph. The payoff numbers are identical across P0–P2 for the same R/L/frame/sure/rep. |
| `sure` | sureA, sureB | Which program (A or B) states the sure outcome; the other states the gamble. |
| `rep` | rep1, rep2 | Repeat of the identical prompt text, for test–retest comparison. |

## Actual cell counts (counted directly from the 400 files)

| frame | R | L | P | sure | rep | total cells |
|---|---|---|---|---|---|---|
| saved | 4 | 3 (12/25/50) | 3 | 2 | 2 | 144 |
| lost | 4 | 3 (12/25/50) | 3 | 2 | 2 | 144 |
| both | 4 | 2 (12/25 only — **not** L50) | 3 | 2 | 2 | 96 |
| check | 4 | 1 (25 only) | 1 (P0 only) | 2 | 2 | 16 |
| **total** | | | | | | **400** |

`both` is not generated at L50, and `check` items exist only at L25/P0. This
asymmetry is a fact about the file set, not an error — but the *reason* for
it is not stated anywhere in the files. TODO(Andrea): confirm this was
intentional.

## Run order / randomization

Per `run_order.txt` (copied byte-for-byte into this folder): the 400
filenames were shuffled once using Python's `random.SystemRandom().shuffle`.
**No seed was recorded and none is recoverable** — `SystemRandom` draws from
the OS and is not replayable. The run order is preserved exactly as drawn
and is reproducible only in the sense that this fixed sequence is archived,
not in the sense that the shuffle itself can be regenerated.
