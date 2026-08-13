"""Configuration parsing for Formmap."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Track:
    """Artist-declared track context for an arrangement map."""

    title: str
    artist: str
    declared_duration_seconds: int
    requirements_basis: str


@dataclass(frozen=True)
class Section:
    """One declared segment in the planned arrangement."""

    id: str
    position: int
    start_seconds: int
    end_seconds: int
    label: str
    kind: str
    energy: int
    purpose: str
    state: str
    notes: str


@dataclass(frozen=True)
class ArrangementPlan:
    """A declared track arrangement plan."""

    track: Track
    sections: tuple[Section, ...]


def parse_timecode(value: str) -> int:
    """Convert a declared ``MM:SS`` or ``HH:MM:SS`` timecode to seconds."""
    parts = value.split(":")
    if len(parts) not in {2, 3} or any(not part.isdecimal() for part in parts):
        raise ValueError("timecode must use MM:SS or HH:MM:SS with whole-number components")

    values = [int(part) for part in parts]
    if len(values) == 2:
        minutes, seconds = values
        if seconds > 59:
            raise ValueError("seconds must be between 00 and 59")
        return minutes * 60 + seconds

    hours, minutes, seconds = values
    if minutes > 59:
        raise ValueError("minutes must be between 00 and 59 in HH:MM:SS")
    if seconds > 59:
        raise ValueError("seconds must be between 00 and 59")
    return hours * 3_600 + minutes * 60 + seconds


def load_plan(path: Path) -> ArrangementPlan:
    """Load a declared arrangement plan from TOML without inferring audio facts."""
    with path.open("rb") as handle:
        document = tomllib.load(handle)

    track_document = document["track"]
    track = Track(
        title=track_document["title"],
        artist=track_document["artist"],
        declared_duration_seconds=parse_timecode(track_document["declared_duration"]),
        requirements_basis=track_document["requirements_basis"],
    )
    sections = tuple(
        Section(
            id=item["id"],
            position=item["position"],
            start_seconds=parse_timecode(item["start"]),
            end_seconds=parse_timecode(item["end"]),
            label=item["label"],
            kind=item["kind"],
            energy=item["energy"],
            purpose=item["purpose"],
            state=item["state"],
            notes=item["notes"],
        )
        for item in document["sections"]
    )
    ordered_sections = tuple(sorted(sections, key=lambda section: section.position))
    if not ordered_sections:
        raise ValueError("arrangement map requires at least one declared section")
    if len({section.id.casefold() for section in ordered_sections}) != len(ordered_sections):
        raise ValueError("section IDs must be unique without regard to case")
    if any(section.energy < 0 or section.energy > 10 for section in ordered_sections):
        raise ValueError("section energy must be between 0 and 10")
    if any(section.state not in {"draft", "review", "locked"} for section in ordered_sections):
        raise ValueError("section state must be draft, review, or locked")
    if any(section.end_seconds <= section.start_seconds for section in ordered_sections):
        raise ValueError("each section must end after its start")
    if [section.position for section in ordered_sections] != list(
        range(1, len(ordered_sections) + 1)
    ):
        raise ValueError("section positions must be contiguous and begin at 1")
    if ordered_sections[0].start_seconds != 0:
        raise ValueError("first section must start at 00:00")
    for previous, current in zip(ordered_sections, ordered_sections[1:], strict=False):
        if previous.end_seconds < current.start_seconds:
            raise ValueError("declared arrangement contains a gap between sections")
        if previous.end_seconds > current.start_seconds:
            raise ValueError("declared arrangement contains an overlap between sections")
    if ordered_sections[-1].end_seconds != track.declared_duration_seconds:
        raise ValueError("final section must end at the declared track duration")
    return ArrangementPlan(track=track, sections=ordered_sections)
