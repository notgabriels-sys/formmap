"""Behavioral tests for Formmap review outputs."""

import hashlib
import json

import pytest

from formmap import config, report, service


def test_render_markdown_states_the_declared_boundary_and_section_timing() -> None:
    """The human review must expose declared values without claiming audio verification."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "DECLARED ARRANGEMENT MAP" in content
    assert "ACTUAL AUDIO TIMING" in content
    assert "00:00–02:00" in content
    assert "| 1 | entry | Entry | music | 2 | locked |" in content


def test_render_markdown_names_unlocked_declared_sections_as_incomplete() -> None:
    """An unfinished declared state must remain prominent in the human review."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="review",
                notes="Confirm whether the opening texture remains.",
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "INCOMPLETE DECLARED ARRANGEMENT MAP" in content
    assert "Unresolved declared sections: entry" in content


def test_render_markdown_keeps_declared_pipe_and_line_break_text_inside_its_table_cell() -> None:
    """Human notes must not create accidental Markdown columns or rows."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry | texture",
                kind="music",
                energy=2,
                purpose="Establish\nthe first rhythm.",
                state="locked",
                notes="Keep | remove later",
            ),
        ),
    )

    content = report.render_markdown(plan, service.assess(plan))

    assert "Entry \\| texture" in content
    assert "Establish<br>the first rhythm." in content
    assert "Keep \\| remove later" in content


def test_render_csv_exports_declared_timing_and_energy_as_portable_rows() -> None:
    """The spreadsheet-oriented export must retain every declared review value."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
        ),
    )

    content = report.render_csv(plan)

    assert content.splitlines()[0] == (
        "position,id,label,kind,energy,state,start,end,duration_seconds,purpose,notes"
    )
    assert "1,entry,Entry,music,2,locked,00:00,02:00,120,Establish the first rhythm.," in content


def test_render_svg_draws_declared_energy_and_escapes_track_text() -> None:
    """The visual review must be valid SVG even when declared text contains XML characters."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example & transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry < texture",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
        ),
    )

    content = report.render_svg(plan, service.assess(plan))

    assert content.startswith("<svg")
    assert 'data-declared-status="declared"' in content
    assert "Example &amp; transmission" in content
    assert "Entry &lt; texture" in content
    assert "polyline" in content


def test_write_bundle_creates_a_self_contained_review_without_absolute_paths(tmp_path) -> None:
    """A review bundle must contain its four portable artifacts and no local machine path."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
        ),
    )
    output_dir = tmp_path / "formmap-review"

    report.write_bundle(plan, service.assess(plan), output_dir)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "ARRANGEMENT_MAP.md",
        "arrangement-map.svg",
        "arrangement-sequence.csv",
        "manifest.json",
    ]
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["declared_status"] == "declared"
    markdown = (output_dir / "ARRANGEMENT_MAP.md").read_bytes()
    assert manifest["artifacts"]["ARRANGEMENT_MAP.md"] == {
        "bytes": len(markdown),
        "sha256": hashlib.sha256(markdown).hexdigest(),
    }
    assert str(tmp_path) not in json.dumps(manifest)


def test_write_bundle_refuses_to_replace_an_existing_review_directory(tmp_path) -> None:
    """An existing review directory must remain untouched rather than be overwritten."""
    plan = config.ArrangementPlan(
        track=config.Track(
            title="Example transmission",
            artist="Example Artist",
            declared_duration_seconds=120,
            requirements_basis="Artist-declared arrangement intent.",
        ),
        sections=(
            config.Section(
                id="entry",
                position=1,
                start_seconds=0,
                end_seconds=120,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
        ),
    )
    output_dir = tmp_path / "formmap-review"
    output_dir.mkdir()
    marker = output_dir / "keep.txt"
    marker.write_text("preserve", encoding="utf-8")

    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        report.write_bundle(plan, service.assess(plan), output_dir)

    assert marker.read_text(encoding="utf-8") == "preserve"
