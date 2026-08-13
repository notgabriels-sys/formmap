"""Behavioral tests for Formmap's command-line contract."""

from formmap import cli


def test_check_returns_zero_for_a_locked_declared_map_without_writing(tmp_path, capsys) -> None:
    """Checking a locked declaration must be read-only and successful."""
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
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    assert result == 0
    assert "status: declared" in capsys.readouterr().out
    assert sorted(path.name for path in tmp_path.iterdir()) == ["arrangement.toml"]


def test_check_returns_two_and_names_unresolved_declared_sections(tmp_path, capsys) -> None:
    """A valid but unfinished declaration is reviewable and exits with status two."""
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
state = "review"
notes = "Confirm the opening texture."
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    assert result == 2
    output = capsys.readouterr().out
    assert "status: incomplete" in output
    assert "unresolved declared sections: entry" in output


def test_build_writes_a_complete_declared_review_bundle(tmp_path, capsys) -> None:
    """Building a locked plan must create its review artifacts in the requested new folder."""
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
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )
    output_dir = tmp_path / "review"

    result = cli.main(["build", str(plan_path), "--output", str(output_dir)])

    assert result == 0
    assert (output_dir / "ARRANGEMENT_MAP.md").is_file()
    assert (output_dir / "arrangement-sequence.csv").is_file()
    assert (output_dir / "arrangement-map.svg").is_file()
    assert (output_dir / "manifest.json").is_file()
    assert "status: declared" in capsys.readouterr().out


def test_build_writes_an_incomplete_review_and_returns_two(tmp_path, capsys) -> None:
    """An unfinished plan still deserves a bundle, but callers must see its nonzero state."""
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
state = "draft"
notes = "Sketch the movement."
""".strip(),
        encoding="utf-8",
    )
    output_dir = tmp_path / "review"

    result = cli.main(["build", str(plan_path), "--output", str(output_dir)])

    assert result == 2
    assert (output_dir / "ARRANGEMENT_MAP.md").is_file()
    assert "status: incomplete" in capsys.readouterr().out


def test_check_returns_one_with_a_clear_error_for_an_invalid_declaration(tmp_path, capsys) -> None:
    """Malformed declared input must not look like a reviewable incomplete plan."""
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

    result = cli.main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert result == 1
    assert captured.out == ""
    assert "formmap: invalid plan: section energy must be between 0 and 10" in captured.err


def test_check_returns_one_when_a_toml_field_has_the_wrong_type(tmp_path, capsys) -> None:
    """A mistyped declared value must be reported as invalid input rather than traceback."""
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
energy = "high"
purpose = "Establish the first rhythm."
state = "locked"
notes = ""
""".strip(),
        encoding="utf-8",
    )

    result = cli.main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert result == 1
    assert captured.out == ""
    assert captured.err.startswith("formmap: invalid plan:")
