"""Behavioral tests for declared arrangement-plan parsing."""

import pytest

from formmap import config


def test_parse_timecode_converts_minutes_and_seconds_to_total_seconds() -> None:
    """A two-part timecode must become its literal duration in seconds."""
    assert config.parse_timecode("01:30") == 90


def test_parse_timecode_converts_hours_minutes_and_seconds_to_total_seconds() -> None:
    """A three-part timecode must retain its literal hour component."""
    assert config.parse_timecode("01:02:03") == 3723


def test_parse_timecode_rejects_a_seconds_component_outside_the_clock_range() -> None:
    """A declared clock value such as 01:60 must not normalize silently."""
    with pytest.raises(ValueError, match="seconds"):
        config.parse_timecode("01:60")


def test_parse_timecode_rejects_an_hours_format_with_an_invalid_minutes_component() -> None:
    """A declared HH:MM:SS value may not silently normalize 60 minutes."""
    with pytest.raises(ValueError, match="minutes"):
        config.parse_timecode("01:60:00")


def test_parse_timecode_rejects_an_unsupported_number_of_components() -> None:
    """A timecode without minutes and seconds must explain the accepted syntax."""
    with pytest.raises(ValueError, match="MM:SS"):
        config.parse_timecode("01")


def test_load_plan_returns_declared_track_and_section_seconds(tmp_path) -> None:
    """A valid declaration must expose typed timing and energy values."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "06:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "06:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    plan = config.load_plan(plan_path)

    assert plan.track.declared_duration_seconds == 360
    assert plan.sections[0].start_seconds == 0
    assert plan.sections[0].end_seconds == 360
    assert plan.sections[0].energy == 2


def test_load_plan_rejects_an_empty_declared_section_list(tmp_path) -> None:
    """An arrangement map without any declared interval cannot be reviewed."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
sections = []

[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "06:00"
requirements_basis = "Artist-declared arrangement intent."
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="at least one"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_gap_between_declared_section_boundaries(tmp_path) -> None:
    """A planned timeline with undeclared elapsed time must be rejected."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "00:30"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""

[[sections]]
id = "continuation"
position = 2
start = "00:45"
end = "02:00"
label = "Continuation"
kind = "music"
energy = 5
purpose = "Develop the movement."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="gap"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_overlap_between_declared_section_boundaries(tmp_path) -> None:
    """Two sections may not claim the same part of a planned timeline."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "00:30"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""

[[sections]]
id = "continuation"
position = 2
start = "00:20"
end = "02:00"
label = "Continuation"
kind = "music"
energy = 5
purpose = "Develop the movement."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="overlap"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_timeline_that_ends_before_the_declared_track_duration(
    tmp_path,
) -> None:
    """The final planned boundary must equal the declared track duration."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "01:50"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="declared track duration"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_timeline_that_does_not_start_at_zero(tmp_path) -> None:
    """A complete declared map must account for the track from its first second."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:10"
end = "02:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="start at 00:00"):
        config.load_plan(plan_path)


def test_load_plan_rejects_noncontiguous_declared_section_positions(tmp_path) -> None:
    """Section positions must form a complete declared order beginning at one."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "01:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""

[[sections]]
id = "continuation"
position = 3
start = "01:00"
end = "02:00"
label = "Continuation"
kind = "music"
energy = 5
purpose = "Develop the movement."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="positions must be contiguous"):
        config.load_plan(plan_path)


def test_load_plan_rejects_section_ids_that_only_differ_by_case(tmp_path) -> None:
    """Section IDs need a case-insensitive unique identity in exported data."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "01:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""

[[sections]]
id = "ENTRY"
position = 2
start = "01:00"
end = "02:00"
label = "Continuation"
kind = "music"
energy = 5
purpose = "Develop the movement."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unique"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_energy_value_outside_the_declared_scale(tmp_path) -> None:
    """The exported energy trace is meaningful only for values from zero through ten."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "02:00"
label = "Entry"
kind = "music"
energy = 11
purpose = "Establish the first rhythm."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="energy"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_unknown_declared_section_state(tmp_path) -> None:
    """The review result must not silently treat an unknown state as ready."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "02:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "archived"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="state"):
        config.load_plan(plan_path)


def test_load_plan_rejects_a_zero_length_declared_section(tmp_path) -> None:
    """Every section needs a positive interval before it can appear in a map."""
    plan_path = tmp_path / "arrangement.toml"
    plan_path.write_text(
        """
[track]
title = "Example transmission"
artist = "Example Artist"
declared_duration = "02:00"
requirements_basis = "Artist-declared arrangement intent."

[[sections]]
id = "entry"
position = 1
start = "00:00"
end = "00:00"
label = "Entry"
kind = "music"
energy = 2
purpose = "Establish the first rhythm."
state = "locked"
notes = ""

[[sections]]
id = "continuation"
position = 2
start = "00:00"
end = "02:00"
label = "Continuation"
kind = "music"
energy = 5
purpose = "Develop the movement."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="end after its start"):
        config.load_plan(plan_path)
