# Formmap

Formmap is a small offline CLI for turning a **declared** track-arrangement plan into a clear review bundle: a Markdown map, spreadsheet-friendly sequence, SVG energy curve, and manifest.

It is useful when a track's form needs to be discussed precisely before or between arrangement sessions: where the movement begins, where it holds back, what each section is meant to do, and which choices are still open.

It works from a TOML plan you write. It never reads audio, opens a DAW project, contacts a service, or infers musical facts from a filename.

## What it checks

- Valid `MM:SS` or `HH:MM:SS` declaration timecodes.
- A positive, continuous timeline from `00:00` to the declared track duration.
- No gaps or overlaps between declared sections.
- Contiguous section positions beginning at `1`.
- Case-insensitively unique section IDs.
- A declared energy value from `0` through `10`.
- Explicit section state: `draft`, `review`, or `locked`.

The assessment is deliberately narrow:

- `declared` means every section in the written plan is marked `locked`.
- `incomplete` means one or more written sections remain `draft` or `review`.

Neither status validates the real audio, mix, master, performance, cut, release, or any external platform state.

## Install

Formmap requires Python 3.11 or later.

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e .
python -m pytest -q
```

## Quick start

Copy the fictional example, then check it without writing anything:

```bash
cp examples/formmap-example.toml my-track.toml
formmap check my-track.toml
```

Build a new review folder when the plan looks right:

```bash
formmap build my-track.toml --output review/formmap-example
```

`build` refuses to overwrite an existing output directory. Choose a new folder for another review pass.

## Plan format

Every plan has one `[track]` table and one or more `[[sections]]` tables.

```toml
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "06:48"
requirements_basis = "Artist-declared arrangement intent, captured during a listening review."

[[sections]]
id = "opening"
position = 1
start = "00:00"
end = "01:00"
label = "Opening"
kind = "music"
energy = 2
purpose = "Establish pulse and room for the first texture."
state = "locked"
notes = ""
```

| Field | Meaning |
| --- | --- |
| `declared_duration` | The planned full duration, written as `MM:SS` or `HH:MM:SS`. It is not measured from audio. |
| `id` | A stable, case-insensitively unique section identifier. |
| `position` | A unique, contiguous ordering number starting at `1`. |
| `start`, `end` | The planned section boundary. Sections must join exactly, with no gap or overlap. |
| `label`, `kind`, `purpose`, `notes` | Human review fields. Use your own vocabulary. |
| `energy` | A declared review value from `0` to `10`; it does not analyze loudness or musical intensity. |
| `state` | `draft`, `review`, or `locked`. Only `locked` sections produce the `declared` status. |

## Outputs

`formmap build` writes exactly four files into the new output directory:

| File | Use |
| --- | --- |
| `ARRANGEMENT_MAP.md` | A human-readable declared plan and review state. |
| `arrangement-sequence.csv` | A portable table for spreadsheet or production-note review. |
| `arrangement-map.svg` | A static declared energy curve and section strip. |
| `manifest.json` | Portable metadata plus SHA-256 and byte count for each generated artifact. |

The outputs intentionally avoid absolute local paths. They state the boundary that the plan is declared, not audio-verified.

## Exit codes

| Code | Meaning |
| ---: | --- |
| `0` | The plan is structurally valid and every declared section is `locked`. |
| `2` | The plan is structurally valid but has at least one `draft` or `review` section. A `build` still writes the review bundle. |
| `1` | The plan is invalid or the requested output cannot be written. |

## Boundaries

Formmap is a creative-review aid, not an audio-analysis or release-approval system. It cannot know whether the real arrangement has changed, whether a transition works musically, whether a master is compliant, or whether a release is ready. Use the map as a short, inspectable statement of intent alongside actual listening and production work.

## License

[MIT](LICENSE)
