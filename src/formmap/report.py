"""Review-bundle rendering for Formmap."""

import csv
import hashlib
import json
from html import escape
from io import StringIO
from pathlib import Path

from formmap.config import ArrangementPlan
from formmap.service import Assessment

DECLARED_BOUNDARY = (
    "DECLARED ARRANGEMENT MAP - ACTUAL AUDIO TIMING, ARRANGEMENT CONTENT, MIX, "
    "MASTER, PERFORMANCE, AND RELEASE STATUS UNVERIFIED"
)
INCOMPLETE_BOUNDARY = (
    "INCOMPLETE DECLARED ARRANGEMENT MAP - ONE OR MORE SECTIONS REMAIN DRAFT OR "
    "IN REVIEW; ACTUAL AUDIO TIMING, ARRANGEMENT CONTENT, MIX, MASTER, PERFORMANCE, "
    "AND RELEASE STATUS UNVERIFIED"
)


def format_timecode(seconds: int) -> str:
    """Format declared seconds as a stable display timecode."""
    minutes, seconds_component = divmod(seconds, 60)
    hours, minutes_component = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes_component:02d}:{seconds_component:02d}"
    return f"{minutes:02d}:{seconds_component:02d}"


def markdown_cell(value: str) -> str:
    """Keep declared text within one portable Markdown table cell."""
    return (
        value.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "<br>")
    )


def render_markdown(plan: ArrangementPlan, assessment: Assessment) -> str:
    """Render a human review of declared arrangement values only."""
    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    lines = [
        f"# Formmap: {plan.track.title}",
        "",
        "## Declared assessment",
        "",
        f"**Status:** {assessment.status}",
        "",
        f"**Boundary:** {boundary}",
        "",
        f"**Artist:** {plan.track.artist}",
        f"**Declared duration:** {format_timecode(plan.track.declared_duration_seconds)}",
        f"**Declared basis:** {plan.track.requirements_basis}",
        "",
        "## Section sequence",
        "",
        "| Position | ID | Label | Kind | Energy | State | Interval | Purpose | Notes |",
        "| ---: | --- | --- | --- | ---: | --- | --- | --- | --- |",
    ]
    if assessment.unresolved_section_ids:
        lines.extend(
            [
                "",
                f"**Unresolved declared sections: {', '.join(assessment.unresolved_section_ids)}**",
                "",
            ]
        )
    for section in plan.sections:
        interval = (
            f"{format_timecode(section.start_seconds)}–{format_timecode(section.end_seconds)}"
        )
        row_tail = (
            f"{section.energy} | {markdown_cell(section.state)} | {interval} | "
            f"{markdown_cell(section.purpose)} | {markdown_cell(section.notes)} |"
        )
        row_head = (
            f"| {section.position} | {markdown_cell(section.id)} | "
            f"{markdown_cell(section.label)} | {markdown_cell(section.kind)} | "
        )
        lines.append(f"{row_head}{row_tail}")
    return "\n".join(lines) + "\n"


def render_csv(plan: ArrangementPlan) -> str:
    """Render declared arrangement sections as a portable CSV table."""
    fields = (
        "position",
        "id",
        "label",
        "kind",
        "energy",
        "state",
        "start",
        "end",
        "duration_seconds",
        "purpose",
        "notes",
    )
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for section in plan.sections:
        writer.writerow(
            {
                "position": section.position,
                "id": section.id,
                "label": section.label,
                "kind": section.kind,
                "energy": section.energy,
                "state": section.state,
                "start": format_timecode(section.start_seconds),
                "end": format_timecode(section.end_seconds),
                "duration_seconds": section.end_seconds - section.start_seconds,
                "purpose": section.purpose,
                "notes": section.notes,
            }
        )
    return buffer.getvalue()


def render_svg(plan: ArrangementPlan, assessment: Assessment) -> str:
    """Render a static SVG of declared section energy values only."""
    width = 1_200
    height = 720
    left = 92
    right = 72
    chart_top = 174
    chart_bottom = 524
    section_top = 568
    section_height = 68
    chart_width = width - left - right
    chart_height = chart_bottom - chart_top
    duration = plan.track.declared_duration_seconds
    status_color = "#B99A6B" if assessment.status == "declared" else "#D9A566"

    def x_position(seconds: int) -> float:
        return left + (seconds / duration) * chart_width

    def y_position(energy: int) -> float:
        return chart_bottom - (energy / 10) * chart_height

    points: list[str] = []
    for section in plan.sections:
        y = y_position(section.energy)
        points.extend(
            (
                f"{x_position(section.start_seconds):.2f},{y:.2f}",
                f"{x_position(section.end_seconds):.2f},{y:.2f}",
            )
        )

    escaped_title = escape(plan.track.title)
    escaped_artist = escape(plan.track.artist)
    escaped_status = escape(assessment.status, quote=True)
    svg_lines = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" '
            'aria-labelledby="formmap-title formmap-description" '
            f'data-declared-status="{escaped_status}">'
        ),
        f'  <title id="formmap-title">Declared arrangement map for {escaped_title}</title>',
        (
            '  <desc id="formmap-description">Artist-declared arrangement and energy '
            "values only. Actual audio timing, arrangement content, mix, master, performance, "
            "and release status are unverified.</desc>"
        ),
        '  <rect width="1200" height="720" fill="#202124"/>',
        '  <rect x="0" y="0" width="1200" height="8" fill="#B99A6B"/>',
        '  <text x="92" y="66" fill="#F2EDE4" font-family="Arial, sans-serif" '
        'font-size="28" font-weight="700">FORMMAP / DECLARED ARRANGEMENT REVIEW</text>',
        f'  <text x="92" y="104" fill="#F2EDE4" font-family="Arial, sans-serif" '
        f'font-size="20">{escaped_title}</text>',
        f'  <text x="92" y="132" fill="#C7BFB4" font-family="Arial, sans-serif" '
        f'font-size="14">{escaped_artist} · declared duration '
        f"{format_timecode(duration)} · status {escape(assessment.status)}</text>",
    ]

    for energy in range(0, 11, 2):
        y = y_position(energy)
        svg_lines.extend(
            (
                f'  <line x1="{left}" y1="{y:.2f}" x2="{width - right}" y2="{y:.2f}" '
                'stroke="#4A4743" stroke-width="1"/>',
                f'  <text x="{left - 16}" y="{y + 5:.2f}" text-anchor="end" '
                'fill="#C7BFB4" font-family="Arial, sans-serif" font-size="12">'
                f"{energy}</text>",
            )
        )

    svg_lines.extend(
        (
            f'  <line x1="{left}" y1="{chart_bottom}" x2="{width - right}" '
            f'y2="{chart_bottom}" stroke="#F2EDE4" stroke-width="1"/>',
            f'  <polyline points="{" ".join(points)}" fill="none" stroke="{status_color}" '
            'stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>',
            f'  <text x="{left}" y="{chart_bottom + 34}" fill="#C7BFB4" '
            'font-family="Arial, sans-serif" font-size="12">00:00</text>',
            f'  <text x="{width - right}" y="{chart_bottom + 34}" text-anchor="end" '
            'fill="#C7BFB4" font-family="Arial, sans-serif" font-size="12">'
            f"{format_timecode(duration)}</text>",
            f'  <text x="{left}" y="{chart_top - 18}" fill="#C7BFB4" '
            'font-family="Arial, sans-serif" font-size="12">DECLARED ENERGY (0-10)</text>',
        )
    )

    for section in plan.sections:
        x = x_position(section.start_seconds)
        section_width = x_position(section.end_seconds) - x
        fill = "#413C35" if section.state == "locked" else "#4C3C2F"
        interval = (
            f"{format_timecode(section.start_seconds)}-{format_timecode(section.end_seconds)}"
        )
        svg_lines.extend(
            (
                f'  <rect x="{x:.2f}" y="{section_top}" width="{section_width:.2f}" '
                f'height="{section_height}" fill="{fill}" stroke="#6C6255" stroke-width="1"/>',
                f'  <text x="{x + 12:.2f}" y="{section_top + 28}" fill="#F2EDE4" '
                'font-family="Arial, sans-serif" font-size="13" font-weight="700">'
                f"{escape(section.label)}</text>",
                f'  <text x="{x + 12:.2f}" y="{section_top + 50}" fill="#C7BFB4" '
                'font-family="Arial, sans-serif" font-size="11">'
                f"{interval} · "
                f"{escape(section.state)}</text>",
            )
        )

    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    svg_lines.extend(
        (
            f'  <text x="92" y="682" fill="#C7BFB4" font-family="Arial, sans-serif" '
            f'font-size="10">{escape(boundary)}</text>',
            "</svg>",
        )
    )
    return "\n".join(svg_lines) + "\n"


def write_bundle(plan: ArrangementPlan, assessment: Assessment, output_dir: Path) -> None:
    """Write a new portable review bundle from a declared arrangement plan."""
    output_dir = Path(output_dir)
    if output_dir.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output_dir}")
    artifacts = {
        "ARRANGEMENT_MAP.md": render_markdown(plan, assessment),
        "arrangement-sequence.csv": render_csv(plan),
        "arrangement-map.svg": render_svg(plan, assessment),
    }
    output_dir.mkdir(parents=True)
    for name, content in artifacts.items():
        (output_dir / name).write_text(content, encoding="utf-8")

    boundary = INCOMPLETE_BOUNDARY if assessment.status == "incomplete" else DECLARED_BOUNDARY
    manifest = {
        "schema_version": 1,
        "tool": "formmap",
        "declared_status": assessment.status,
        "boundary": boundary,
        "track": {
            "title": plan.track.title,
            "artist": plan.track.artist,
            "declared_duration_seconds": plan.track.declared_duration_seconds,
            "requirements_basis": plan.track.requirements_basis,
        },
        "assessment": {
            "locked_section_count": assessment.locked_section_count,
            "unresolved_section_ids": list(assessment.unresolved_section_ids),
        },
        "artifacts": {
            name: {
                "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                "bytes": len(content.encode("utf-8")),
            }
            for name, content in artifacts.items()
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
