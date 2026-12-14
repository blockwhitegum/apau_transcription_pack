# APAU Transcription v6.2 · Listening and MIDI repair

**English** · [中文说明与十道题目](README.zh-CN.md)

[Workbook](docs/APAU_扒谱任务书_v6.xlsx) · [Worked comparisons](docs/专家反馈与判例.md) · [Listening desk](听审工作台.html) · [Scoring](DESIGN_TRANSCRIPTION.md) · [Test results](audit/README.md) · [Rights](LICENSE_AND_CREDITS.md)

**Public practice set, in Chinese.** The full repository contains candidate solutions. For a clean attempt use just one `tasks/<ID>/input/` directory. For review download the full checkout and open the HTML locally. The `private/` directory is a packaging boundary, not a privacy claim. Shared references and prior releases rule out a claim of unseen evaluation. Public access is not a redistribution or training license.

Five listening assignments require paired lines and a rehearsal decision. Five repair assignments require an edited `fixed.mid` and evidence in `report.md`. The 6.2 checks distinguish timing tolerances from a change of voice, a spurious attack or a missed cue. Compare the [acceptable pickup](examples/E05/positive/) with the [wrong-track version](examples/E05/negative/). Every section needs two verifiable event references and two independent judgments. Missing evidence, review disputes and unusable deliveries are distinct outcomes.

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

Python 3.11. Validation checks 156 packaged files, including 14 WAVs, 10 MIDI files, the workbook and the desk. Each packaging command creates ten separate ZIP files with checksums. For one task add `--task U01`.

```powershell
python -m pip install -r requirements.lock
python -B -m apau_transcription verify
python -B -m unittest discover -s tests
python -B -m apau_transcription pack --audience input
python -B -m apau_transcription pack --audience evaluator
```

## Evidence and limitations

The [900 numeric proxies](audit/v62.json) peaked at 20.3869. Another [528 variants](audit/grid_hints.json) received privileged timing hints and peaked at 23.6310. The stress runs assume perfect explanations wherever the musical work qualifies; they do not depend on placeholders being rejected. This is not proof of a universal 30-point ceiling. [Boundary tests](audit/boundaries.json) use simulated votes only. Human listening sign-off, independent model trials, clearance and a native DAW round trip remain outstanding. See [release status](dist/release_status.json) and [review procedure](docs/工程交接.md).
