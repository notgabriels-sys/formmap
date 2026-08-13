"""Behavioral tests for Formmap's declared-plan assessment."""

from formmap import config, service


def test_assess_marks_an_all_locked_declared_arrangement_as_complete() -> None:
    """Only explicitly locked sections make the declared map complete."""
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

    assessment = service.assess(plan)

    assert assessment.status == "declared"
    assert assessment.unresolved_section_ids == ()


def test_assess_counts_locked_sections_and_lists_declared_review_gaps() -> None:
    """Draft and review states must remain visible instead of being treated as locked."""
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
                end_seconds=60,
                label="Entry",
                kind="music",
                energy=2,
                purpose="Establish the first rhythm.",
                state="locked",
                notes="",
            ),
            config.Section(
                id="continuation",
                position=2,
                start_seconds=60,
                end_seconds=120,
                label="Continuation",
                kind="music",
                energy=5,
                purpose="Develop the movement.",
                state="review",
                notes="Confirm the transition.",
            ),
        ),
    )

    assessment = service.assess(plan)

    assert assessment.status == "incomplete"
    assert assessment.locked_section_count == 1
    assert assessment.unresolved_section_ids == ("continuation",)
