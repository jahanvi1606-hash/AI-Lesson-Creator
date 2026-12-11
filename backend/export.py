
"""Generate PDFs for lessons and both QC audit reports."""

import re
from html import escape
from io import BytesIO
from urllib.parse import urlparse

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
    Preformatted,
    LongTable,
    TableStyle,
)

PRIMARY = colors.HexColor("#633F57")
TEXT = colors.HexColor("#293241")
MUTED = colors.HexColor("#64748B")

styles = getSampleStyleSheet()

TITLE = ParagraphStyle(
    "ExportTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=19,
    leading=25,
    textColor=PRIMARY,
    spaceAfter=12,
)

HEADING = ParagraphStyle(
    "ExportHeading",
    parent=styles["Heading2"],
    fontSize=12.5,
    leading=18,
    textColor=PRIMARY,
    spaceBefore=15,
    spaceAfter=7,
)

SUBHEADING = ParagraphStyle(
    "ExportSubheading",
    parent=styles["Heading3"],
    fontSize=10.5,
    leading=15,
    textColor=TEXT,
    spaceBefore=10,
    spaceAfter=5,
)

BODY = ParagraphStyle(
    "ExportBody",
    parent=styles["BodyText"],
    fontSize=9.5,
    leading=15,
    textColor=TEXT,
    spaceAfter=7,
    splitLongWords=True,
)

SMALL = ParagraphStyle(
    "ExportSmall",
    parent=BODY,
    fontSize=8.5,
    leading=13,
    textColor=MUTED,
)


MINOR_HEADING = ParagraphStyle(
    "ExportMinorHeading",
    parent=SUBHEADING,
    fontSize=9.5,
    leading=14,
    spaceBefore=8,
    spaceAfter=4,
)

LIST_TEXT = ParagraphStyle(
    "ExportListText",
    parent=BODY,
    leftIndent=14,
    firstLineIndent=-10,
    spaceAfter=5,
)

CODE_TEXT = ParagraphStyle(
    "ExportCodeText",
    parent=BODY,
    fontName="Courier",
    fontSize=8.3,
    leading=11,
    leftIndent=8,
    rightIndent=6,
    spaceBefore=5,
    spaceAfter=10,
    backColor=colors.HexColor("#F5F2F6"),
)

QUOTE_TEXT = ParagraphStyle(
    "ExportQuoteText",
    parent=BODY,
    leftIndent=13,
    textColor=MUTED,
)

TABLE_TEXT = ParagraphStyle(
    "ExportTableText",
    parent=BODY,
    fontSize=8,
    leading=11,
    spaceAfter=0,
)


def _text(value):
    """Escape text before inserting into PDF markup."""
    if isinstance(value, list):
        value = ", ".join(str(item) for item in value)

    return escape(
        str(value if value is not None else "")
    )


def _line(story, value, style=BODY):
    if value is not None and str(value).strip():
        story.append(
            Paragraph(
                _text(value).replace("\n", "<br/>"),
                style,
            )
        )


def _section(story, heading):
    story.append(
        Paragraph(_text(heading), HEADING)
    )



def _inline_markdown(value):
    """Translate common inline Markdown to safe ReportLab Paragraph markup.

    Raw source content is always escaped. The only tags introduced are ones
    built here from Markdown syntax; untrusted HTML is never interpreted.
    """
    text = str(value if value is not None else "")
    out = []
    i = 0

    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text) and text[i + 1] in r"\\`*_{}[]()#+-.!>":
            out.append(escape(text[i + 1]))
            i += 2
            continue

        if text[i] == "[":
            match = re.match(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", text[i:])
            if match:
                label, url = match.groups()
                out.append(
                    f'<link href="{escape(url, quote=True)}" color="#633F57">'
                    f'{escape(label)}</link>'
                )
                i += len(match.group(0))
                continue

        if text[i] == "`":
            closing = text.find("`", i + 1)
            if closing > i + 1:
                out.append(f'<font name="Courier">{escape(text[i+1:closing])}</font>')
                i = closing + 1
                continue

        if text.startswith("**", i) or text.startswith("__", i):
            marker = text[i:i + 2]
            closing = text.find(marker, i + 2)
            if closing > i + 2:
                out.append(f"<b>{_inline_markdown(text[i+2:closing])}</b>")
                i = closing + 2
                continue

        if text[i] in ("*", "_"):
            marker = text[i]
            closing = text.find(marker, i + 1)
            if closing > i + 1:
                out.append(f"<i>{_inline_markdown(text[i+1:closing])}</i>")
                i = closing + 1
                continue

        out.append(escape(text[i]))
        i += 1

    return "".join(out)


def _markdown_content(story, content):
    """Render lesson Markdown without exposing raw **, backticks or fences.

    Handles headings, paragraphs, bullets, numbered lists, inline emphasis,
    links, and monospaced fenced code using only ReportLab (no new package).
    Structured list/dict lesson content remains supported.
    """
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict):
                heading = block.get("heading") or block.get("title") or "Section"
                minutes = block.get("duration_minutes")
                if minutes is not None:
                    heading = f"{heading} ({minutes} min)"
                _section(story, heading)
                _markdown_content(story, block.get("content") or block.get("text") or "")
            else:
                _markdown_content(story, block)
        return

    if isinstance(content, dict):
        _markdown_content(
            story,
            content.get("sections") or content.get("content") or str(content),
        )
        return

    if not str(content or "").strip():
        _line(story, "No lesson content has been entered.", SMALL)
        return

    paragraph_lines = []
    code_lines = []
    table_lines = []
    fence_marker = None

    def split_table_row(value):
        return [cell.strip() for cell in value.strip().strip('|').split('|')]

    def flush_table():
        if not table_lines:
            return
        valid = (
            len(table_lines) >= 2
            and all(
                re.fullmatch(r':?-{3,}:?', cell)
                for cell in split_table_row(table_lines[1])
            )
        )
        if valid:
            table_rows = [split_table_row(table_lines[0])]
            table_rows.extend(split_table_row(row) for row in table_lines[2:])
            count = max(len(row) for row in table_rows)
            cells = [
                [Paragraph(_inline_markdown(row[i] if i < len(row) else ''), TABLE_TEXT)
                 for i in range(count)]
                for row in table_rows
            ]
            table = LongTable(
                cells,
                colWidths=[(174 * mm) / count] * count,
                repeatRows=1,
                hAlign='LEFT',
            )
            table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F3EBF2')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                 [colors.white, colors.HexColor('#FAF8FA')]),
                ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.HexColor('#B9A2B4')),
                ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#E8DDE7')),
                ('LEFTPADDING', (0, 0), (-1, -1), 7),
                ('RIGHTPADDING', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(table)
            story.append(Spacer(1, 8))
        else:
            for row in table_lines:
                story.append(Paragraph(_inline_markdown(row), BODY))
        table_lines.clear()

    def flush_paragraph():
        if paragraph_lines:
            joined = " ".join(paragraph_lines).strip()
            if joined:
                story.append(Paragraph(_inline_markdown(joined), BODY))
            paragraph_lines.clear()

    def flush_code():
        if code_lines:
            code = "\n".join(code_lines).expandtabs(4)
            story.append(
                Preformatted(
                    code,
                    CODE_TEXT,
                    maxLineLength=95,
                    splitChars=" /,;",
                )
            )
            code_lines.clear()

    for raw in str(content).splitlines():
        line = raw.strip()
        if fence_marker is None and line.startswith('|') and line.count('|') >= 2:
            flush_paragraph()
            table_lines.append(line)
            continue
        flush_table()
        fence = re.match(r"^(`{3,}|~{3,})([^`]*)$", line)
        if fence:
            marker = fence.group(1)
            if fence_marker is None:
                flush_paragraph()
                fence_marker = marker[0]
            elif marker[0] == fence_marker:
                flush_code()
                fence_marker = None
            else:
                code_lines.append(raw)
            continue

        if fence_marker is not None:
            code_lines.append(raw)
            continue

        if not line:
            flush_paragraph()
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            flush_paragraph()
            level = len(heading.group(1))
            heading_style = HEADING if level <= 2 else (
                SUBHEADING if level == 3 else MINOR_HEADING
            )
            story.append(Paragraph(_inline_markdown(heading.group(2)), heading_style))
            continue

        if re.fullmatch(r"(?:-{3,}|\*{3,}|_{3,})", line):
            flush_paragraph()
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.4,
                    color=colors.HexColor("#E8DDE7"),
                    spaceBefore=5,
                    spaceAfter=9,
                )
            )
            continue

        item = re.match(r"^\s*[-*+•]\s+(.+)$", raw)
        if item:
            flush_paragraph()
            story.append(Paragraph("&#8226; " + _inline_markdown(item.group(1)), LIST_TEXT))
            continue

        numbered = re.match(r"^\s*(\d+[.)])\s+(.+)$", raw)
        if numbered:
            flush_paragraph()
            story.append(
                Paragraph(
                    f"{escape(numbered.group(1))} {_inline_markdown(numbered.group(2))}",
                    LIST_TEXT,
                )
            )
            continue

        if line.startswith("> "):
            flush_paragraph()
            story.append(Paragraph(_inline_markdown(line[2:]), QUOTE_TEXT))
            continue

        paragraph_lines.append(line)

    flush_table()
    flush_paragraph()
    if fence_marker is not None:
        flush_code()


def _references(story, research):
    """Add website, book, and YouTube references."""

    _section(story, "Research References")

    categories = (
        ("websites", "Websites"),
        ("books", "Books"),
        ("videos", "YouTube Videos"),
    )

    for key, heading in categories:
        items = (
            research.get(key, [])
            if isinstance(research, dict)
            else []
        )

        story.append(
            Paragraph(heading, SUBHEADING)
        )

        if not items:
            _line(
                story,
                "No references retrieved.",
                SMALL,
            )
            continue

        for number, item in enumerate(items, 1):
            if not isinstance(item, dict):
                continue

            _line(
                story,
                f"{number}. "
                f"{item.get('title') or 'Untitled source'}",
            )

            details = []

            if item.get("authors"):
                details.append(
                    "Authors: "
                    + ", ".join(
                        map(str, item["authors"])
                    )
                )

            if item.get("published_date"):
                details.append(
                    "Published: "
                    + str(item["published_date"])
                )

            if details:
                _line(
                    story,
                    " | ".join(details),
                    SMALL,
                )

            url = str(item.get("url") or "")

            if urlparse(url).scheme in ("http", "https"):
                safe_url = escape(url, quote=True)

                story.append(
                    Paragraph(
                        f'<link href="{safe_url}" '
                        f'color="#633F57">'
                        f'{safe_url}</link>',
                        SMALL,
                    )
                )

            summary = str(
                item.get("description") or ""
            ).strip()

            if summary:
                short_summary = summary[:350]

                if len(summary) > 350:
                    short_summary += "…"

                _line(
                    story,
                    short_summary,
                    SMALL,
                )


def _qc_report(story, report, report_name):
    """Render a completed QC audit report."""

    if (
        not isinstance(report, dict)
        or not isinstance(report.get("issues"), list)
    ):
        raise ValueError(
            f"{report_name} has not been completed. "
            "Run the QC check before exporting."
        )

    if report.get("summary"):
        _section(story, "Audit Summary")
        _line(story, report["summary"])

    if report.get("overall_assessment"):
        _section(story, "Overall Assessment")
        _line(story, report["overall_assessment"])

    if report.get("status"):
        _line(story, "Overall finding: " + str(report["status"]))

    strengths = report.get("strengths")
    if isinstance(strengths, list) and strengths:
        _section(story, "Strengths")
        for item in strengths:
            _line(story, "• " + str(item))

    checks = report.get("checks")

    if isinstance(checks, list) and checks:
        _section(story, "Evaluation Checks")

        for check in checks:
            if isinstance(check, dict):
                _line(
                    story,
                    f"{check.get('criterion', 'Check')}: "
                    f"{check.get('result', '')} — "
                    f"{check.get('notes', '')}",
                )
            else:
                _line(story, check)

    _section(
        story,
        "Identified Issues and Recommendations",
    )

    if not report["issues"]:
        _line(
            story,
            "No issues were identified by this QC "
            "review. This does not guarantee "
            "the content is error-free.",
        )

    for index, issue in enumerate(
        report["issues"], 1
    ):
        if not isinstance(issue, dict):
            _line(
                story,
                f"{index}. {issue}",
            )
            continue

        story.append(
            Paragraph(
                f"Issue {index}",
                SUBHEADING,
            )
        )

        fields = (
            ("category", "Category"),
            ("severity", "Severity"),
            ("location", "Location"),
            ("issue", "Finding"),
            ("evidence", "Evidence"),
            ("suggestion", "Suggested improvement"),
        )

        for key, label in fields:
            if issue.get(key):
                _line(
                    story,
                    f"{label}: {issue[key]}",
                )

    if report.get("limitations"):
        _section(story, "Audit Limitations")
        _line(story, report["limitations"])


def _footer(canvas, document):
    """Display footer and page numbers."""

    canvas.saveState()

    width, _ = A4

    canvas.setStrokeColor(
        colors.HexColor("#E8DDE7")
    )

    canvas.line(
        18 * mm,
        17 * mm,
        width - 18 * mm,
        17 * mm,
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)

    canvas.drawString(
        18 * mm,
        12 * mm,
        "AI-Lesson-Creator",
    )

    canvas.drawRightString(
        width - 18 * mm,
        12 * mm,
        f"Page {document.page}",
    )

    canvas.restoreState()


def create_pdf(lesson, document_type="lesson"):
    """
    Generate PDF bytes.

    document_type:
      lesson - Final lesson and references
      qc1    - Factual accuracy report
      qc2    - Instructional quality report
    """

    if not isinstance(lesson, dict):
        raise ValueError("Invalid lesson data.")

    if document_type not in {
        "lesson", "qc1", "qc2"
    }:
        raise ValueError(
            "Unknown PDF export type."
        )

    document_titles = {
        "lesson": "Final Lesson and References",
        "qc1": (
            "QC Report 1 — "
            "Research and Factual Accuracy"
        ),
        "qc2": (
            "QC Report 2 — "
            "Instructional Quality"
        ),
    }

    story = [
        Paragraph(
            _text(document_titles[document_type]),
            TITLE,
        )
    ]

    _line(
        story,
        "Lesson: "
        + str(
            lesson.get("title")
            or "Untitled lesson"
        ),
    )

    _line(
        story,
        "Learning objective: "
        + str(
            lesson.get("learning_objective")
            or "Not specified"
        ),
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=0.5,
            color=colors.HexColor("#E8DDE7"),
            spaceBefore=8,
            spaceAfter=8,
        )
    )

    if document_type == "lesson":
        _line(
            story,
            f"Target duration: {lesson.get('duration_minutes', 45)} minutes",
            SMALL,
        )

        _section(
            story,
            "Lesson Content",
        )

        _markdown_content(
            story,
            lesson.get("content")
            or lesson.get("sections")
            or "",
        )

        _references(
            story,
            lesson.get("research") or {},
        )

    else:
        _qc_report(
            story,
            lesson.get(document_type),
            document_titles[document_type],
        )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=19 * mm,
        bottomMargin=22 * mm,
        title=document_titles[document_type],
        author="AI-Lesson-Creator",
    )

    document.build(
        story,
        onFirstPage=_footer,
        onLaterPages=_footer,
    )

    return buffer.getvalue()
