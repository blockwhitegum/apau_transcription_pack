# APAU Transcription v6.1 · Listening and MIDI repair

**English** · [简体中文](README.zh-CN.md)

[Examiner workbook](docs/APAU_扒谱任务书_v6.xlsx) · [Listening desk](听审工作台.html) · [Design and scoring](DESIGN_TRANSCRIPTION.md) · [Release status](dist/release_status.json) · [Rights and provenance](LICENSE_AND_CREDITS.md)

**Private evaluation pilot.** This repository contains candidate solutions. Give the respondent **only** the selected task’s `input/` directory within the authorized evaluation setting. Do not distribute the checkout, examiner archives, workbook or listening desk. No model training. Public redistribution rights have not been verified.

**Blind evaluation:** An earlier public edition contains reusable reference scores and isolated E03 stems. Provide a fresh, offline environment with only the new input archive. Exclude prior participants and flag any potential exposure to older materials; such results do not establish performance on unseen examples.

Ten independent tasks use 14 stereo, 24-bit WAV excerpts from ten transcribed projects. The main mixes total 534.504 seconds. All prompts and reports are in Chinese. Listening tasks ask for a rehearsal decision supported by timed observations and paired short transcriptions; editing tasks require correcting a flawed cue score without erasing valid attacks, rests or part exchanges.

## The 30-point check

In v6.0, numeric-only trials exceeded 30 automated points on six tasks. Allowing full credit for every eligible review raised that count to seven. In v6.1, the highest upper bound among **900 local development trials** (865 distinct submissions by file hash) is **26.86/100**. This is a regression result, **not** an independent model benchmark or a guarantee against arbitrary code.

The U tasks now require two lines of timed pitches per section (40 lines, 339 onsets). The E tasks use five new drafts; repair progress and section readiness are scored separately. The E03 stems are reviewer-only. Only 12 of the 14 WAV files go into respondent packages. See the [test protocol and results](audit/README.md) and [source coverage](docs/工程利用率.md) in Chinese.

## Tasks

| ID | Level | Mix (s) | Decision or edit | Additional media |
|---|:---:|---:|---|---|
| [U01](tasks/U01/input/prompt.md) | L2 | 16.000 | Can the two violin parts move in parallel? | — |
| [U02](tasks/U02/input/prompt.md) | L2 | 117.000 | Can a six-bar bass line reuse an earlier passage? | — |
| [U03](tasks/U03/input/prompt.md) | L2 | 44.000 | Where should the loop click begin? | — |
| [U04](tasks/U04/input/prompt.md) | L3 | 54.000 | Find the first sustained note that breaks a fixed transposition. | — |
| [U05](tasks/U05/input/prompt.md) | L3 | 155.000 | Align two versions before deciding whether to patch a vocal phrase. | Backing track |
| [E01](tasks/E01/input/prompt.md) | L2 | 29.538 | Preserve the offset between mallet responses and lead cues. | Draft MIDI |
| [E02](tasks/E02/input/prompt.md) | L2 | 26.667 | Repair guitar double stops and the handoff to vocals. | Draft MIDI, backing track |
| [E03](tasks/E03/input/prompt.md) | L3 | 36.364 | Undo linked quantization of the kick and bass. | Draft MIDI |
| [E04](tasks/E04/input/prompt.md) | L3 | 29.268 | Resolve pickups, alternating voices and unison across two cue tracks. | Draft MIDI |
| [E05](tasks/E05/input/prompt.md) | L3 | 26.667 | Repair the vocal, guitar and bass exchange. | Draft MIDI |

## Run locally

Use Python 3.11 from the repository root. Scoring U tasks and packaging need only the standard library. Install the locked dependencies for E tasks and the complete test suite. The tools run offline after installation.

```sh
python -m pip install -r requirements.lock
python -m apau_transcription verify
python -B -m unittest discover -s tests
python tasks/E03/private/score.py tasks/E03/private/reference
```

The reference should return `program: 70`, `status: PENDING_REVIEW`, `interval: [70, 100]`, `total: null`. The remaining 30 points depend on four evidence checks. This is **not** a model result or human sign-off.

## Package and evaluate

```sh
python -m apau_transcription pack --audience input --task U05
python -m apau_transcription pack --audience evaluator
```

Omit `--task` for one ZIP per task. `dist/input/` contains candidate-only archives. **`dist/evaluator/` includes answers.** Neither output directory is tracked. Each ZIP is verified against the [SHA-256 manifest](dist/manifest.json) and has its own checksum sidecar.

1. Read `input/prompt.md` and `answer_contract.json`. U tasks require `report.md` with a JSON result block; E tasks require `report.md` and `fixed.mid`. Both require sections A–D.
2. Put a submission in `work/E03/submission/` and run `python tasks/E03/private/score.py work/E03/submission`. Review only eligible evidence. Copy `private/reviews_template.json` to `work/E03/reviews.json`, record the decisions and rerun the command with `--reviews work/E03/reviews.json`.
3. For reference review, open `听审工作台.html` **locally**, next to `tasks/`. The desk synthesizes optional timing cues, not an instrument render. Record decisions in a working copy of the workbook, not the tracked master.

## Validation boundary

94 automated checks passed: 80 scoring regressions, 5 release checks and 9 v6.1 acceptance checks. Both sets of ten archives were built and verified locally. The 14 WAV files and 5 reference MIDIs are unchanged. The workbook retains its original filename but contains v6.1. The repository excludes original DAW sessions, the full MP3 collection, workstation paths, internal links and unrelated source filenames.

Human listening sign-off, native REAPER round-trip, real-browser playback and blind model runs are pending. Difficulty labels are provisional. See the [Chinese handoff guide](docs/工程交接.md) for the review workflow and failure cases.
