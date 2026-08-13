"""Arrangement-plan assessment for Formmap."""

from dataclasses import dataclass

from formmap.config import ArrangementPlan


@dataclass(frozen=True)
class Assessment:
    """Declared readiness state for an arrangement map."""

    status: str
    locked_section_count: int
    unresolved_section_ids: tuple[str, ...]


def assess(plan: ArrangementPlan) -> Assessment:
    """Assess only the declared review state of a valid arrangement plan."""
    unresolved_section_ids = tuple(
        section.id for section in plan.sections if section.state != "locked"
    )
    status = "incomplete" if unresolved_section_ids else "declared"
    return Assessment(
        status=status,
        locked_section_count=len(plan.sections) - len(unresolved_section_ids),
        unresolved_section_ids=unresolved_section_ids,
    )
