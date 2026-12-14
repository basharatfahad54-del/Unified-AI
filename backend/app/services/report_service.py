from __future__ import annotations

import io
import os
import re
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

import reportlab
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import get_settings
from app.processing.text_utils import split_paragraphs_with_offsets

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN_X = 0.6 * inch
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN_X  # ~7.05in

INK = colors.HexColor("#151A24")
MUTED = colors.HexColor("#5B6475")
FAINT = colors.HexColor("#8A93A5")
ACCENT = colors.HexColor("#6D28D9")
BLUE = colors.HexColor("#2563EB")
CYAN = colors.HexColor("#0891B2")
MAGENTA = colors.HexColor("#C026D3")
RULE = colors.HexColor("#DCE3EF")
PANEL = colors.HexColor("#F5F7FC")
PANEL_DARK = colors.HexColor("#101426")
WHITE = colors.white

LABEL_META: dict[str, dict[str, Any]] = {
    "strong_ai": {
        "title": "Strong AI-like pattern",
        "short": "AI-like",
        "color": colors.HexColor("#B42318"),
        "bg": colors.HexColor("#FDE4E2"),
        "border": colors.HexColor("#F3B4AE"),
        "mark": "#FADBD8",
        "bar": colors.HexColor("#D64545"),
    },
    "mixed": {
        "title": "Mixed / uncertain",
        "short": "Mixed",
        "color": colors.HexColor("#92400E"),
        "bg": colors.HexColor("#FDF0D5"),
        "border": colors.HexColor("#F2D08A"),
        "mark": "#FCEFC7",
        "bar": colors.HexColor("#E0A72E"),
    },
    "weak_ai": {
        "title": "Weak AI signals",
        "short": "Weak AI",
        "color": colors.HexColor("#1D4ED8"),
        "bg": colors.HexColor("#E3EDFD"),
        "border": colors.HexColor("#B7CDF3"),
        "mark": "#DDEAFB",
        "bar": colors.HexColor("#3E7BC4"),
    },
    "human_like": {
        "title": "More human-like",
        "short": "Human-like",
        "color": colors.HexColor("#166534"),
        "bg": colors.HexColor("#DCFCE7"),
        "border": colors.HexColor("#A7E3BC"),
        "mark": "#D9F4E3",
        "bar": colors.HexColor("#2E9E6B"),
    },
}

CLASSIFICATION_META: dict[str, dict[str, str]] = {
    "strong_ai_signals": {"title": "Strong AI-like signals", "label": "strong_ai"},
    "mixed_signals": {"title": "Mixed signals", "label": "mixed"},
    "weak_ai_signals": {"title": "Weak AI-like signals", "label": "weak_ai"},
    "mostly_human_like": {"title": "Mostly human-like", "label": "human_like"},
}

_FONTS: dict[str, str] | None = None


def _register_fonts() -> dict[str, str]:
    """Register a Unicode-capable font family, falling back gracefully."""
    global _FONTS
    if _FONTS is not None:
        return _FONTS

    bundled = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    candidates = [
        (
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\ariali.ttf",
            r"C:\Windows\Fonts\arialbi.ttf",
        ),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf",
        ),
        (
            os.path.join(bundled, "Vera.ttf"),
            os.path.join(bundled, "VeraBd.ttf"),
            os.path.join(bundled, "VeraIt.ttf"),
            os.path.join(bundled, "VeraBI.ttf"),
        ),
    ]

    for regular, bold, italic, bold_italic in candidates:
        if not (os.path.exists(regular) and os.path.exists(bold)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("UAHFont", regular))
            pdfmetrics.registerFont(TTFont("UAHFont-Bold", bold))
            italic_font = italic if os.path.exists(italic) else regular
            bold_italic_font = bold_italic if os.path.exists(bold_italic) else bold
            pdfmetrics.registerFont(TTFont("UAHFont-Italic", italic_font))
            pdfmetrics.registerFont(TTFont("UAHFont-BoldItalic", bold_italic_font))
            pdfmetrics.registerFontFamily(
                "UAHFont",
                normal="UAHFont",
                bold="UAHFont-Bold",
                italic="UAHFont-Italic",
                boldItalic="UAHFont-BoldItalic",
            )
            _FONTS = {
                "normal": "UAHFont",
                "bold": "UAHFont-Bold",
                "italic": "UAHFont-Italic",
                "bold_italic": "UAHFont-BoldItalic",
            }
            return _FONTS
        except Exception:
            continue

    _FONTS = {
        "normal": "Helvetica",
        "bold": "Helvetica-Bold",
        "italic": "Helvetica-Oblique",
        "bold_italic": "Helvetica-BoldOblique",
    }
    return _FONTS


def _rich(text: str) -> str:
    """Escape text for ReportLab paragraphs while preserving line breaks/spacing."""
    text = escape(text or "")
    lines = text.split("\n")
    rendered: list[str] = []
    for line in lines:
        leading = len(line) - len(line.lstrip(" "))
        body = line[leading:]
        body = re.sub(r" {2,}", lambda m: "&nbsp;" * len(m.group(0)), body)
        rendered.append("&nbsp;" * leading + body)
    return "<br/>".join(rendered)


def _fmt_pct(value: Any) -> str:
    try:
        return f"{float(value):.1f}%"
    except (TypeError, ValueError):
        return "0.0%"


def _fmt_num(value: Any, digits: int = 1) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return "0"


def _fmt_dt(value: str | None, fallback: str) -> str:
    if not value:
        return fallback
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    except ValueError:
        return str(value)


def _safe_report_id(value: str | None) -> str:
    cleaned = "".join(ch for ch in (value or "").upper() if ch.isalnum() or ch in "-_")
    return cleaned[:48]


def _build_styles() -> dict[str, ParagraphStyle]:
    fonts = _register_fonts()
    base = getSampleStyleSheet()

    def make(name: str, **kwargs: Any) -> ParagraphStyle:
        kwargs.setdefault("fontName", fonts["normal"])
        return ParagraphStyle(name, parent=base["Normal"], **kwargs)

    styles: dict[str, ParagraphStyle] = {
        "cover_eyebrow": make(
            "CoverEyebrow", fontName=fonts["bold"], fontSize=8.5, leading=12,
            textColor=MUTED, spaceAfter=4,
        ),
        "cover_title": make(
            "CoverTitle", fontName=fonts["bold"], fontSize=28, leading=33,
            textColor=INK, spaceAfter=5,
        ),
        "cover_sub": make("CoverSub", fontSize=10.5, leading=15.5, textColor=MUTED),
        "section": make(
            "Section", fontName=fonts["bold"], fontSize=15, leading=19,
            textColor=INK, spaceBefore=2, spaceAfter=3,
        ),
        "section_kicker": make(
            "SectionKicker", fontName=fonts["bold"], fontSize=7.5, leading=10,
            textColor=ACCENT, spaceAfter=3,
        ),
        "body": make("Body", fontSize=9.5, leading=14.2, textColor=INK, spaceAfter=6),
        "body_tight": make("BodyTight", fontSize=9.5, leading=14.2, textColor=INK),
        "small": make("Small", fontSize=8, leading=11.5, textColor=MUTED),
        "small_ink": make("SmallInk", fontSize=8, leading=11.5, textColor=INK),
        "source": make("Source", fontSize=9.6, leading=15, textColor=INK),
        "source_head": make(
            "SourceHead", fontName=fonts["bold"], fontSize=10.6, leading=15.5,
            textColor=INK,
        ),
        "cell": make("Cell", fontSize=8.2, leading=11, textColor=INK),
        "cell_bold": make(
            "CellBold", fontName=fonts["bold"], fontSize=8.2, leading=11, textColor=INK,
        ),
        "cell_small": make("CellSmall", fontSize=7.6, leading=10.2, textColor=INK),
        "cell_muted": make("CellMuted", fontSize=7.8, leading=10.6, textColor=MUTED),
        "score_ai": make(
            "ScoreAI", fontName=fonts["bold"], fontSize=25, leading=29,
            textColor=LABEL_META["strong_ai"]["color"], alignment=TA_CENTER,
        ),
        "score_human": make(
            "ScoreHuman", fontName=fonts["bold"], fontSize=25, leading=29,
            textColor=LABEL_META["human_like"]["color"], alignment=TA_CENTER,
        ),
        "score_mixed": make(
            "ScoreMixed", fontName=fonts["bold"], fontSize=18, leading=22,
            textColor=LABEL_META["mixed"]["color"], alignment=TA_CENTER,
        ),
        "stat_value": make(
            "StatValue", fontName=fonts["bold"], fontSize=13, leading=16,
            textColor=INK, alignment=TA_CENTER,
        ),
        "stat_label": make(
            "StatLabel", fontSize=7.2, leading=9.5, textColor=MUTED, alignment=TA_CENTER,
        ),
        "sentence_head": make(
            "SentenceHead", fontName=fonts["bold"], fontSize=8.8, leading=12, textColor=INK,
        ),
        "badge": make("Badge", fontName=fonts["bold"], fontSize=8, leading=11),
        "chart_label": make("ChartLabel", fontSize=7.4, leading=10, textColor=MUTED),
        "box_body": make("BoxBody", fontSize=8.4, leading=12.2, textColor=INK),
    }
    for label, meta in LABEL_META.items():
        styles[f"badge_{label}"] = make(
            f"Badge_{label}", fontName=fonts["bold"], fontSize=7.8, leading=10.5,
            textColor=meta["color"],
        )
    return styles


def _accent_strip() -> Table:
    strip = Table(
        [["", "", "", ""]],
        colWidths=[CONTENT_WIDTH * w for w in (0.4, 0.25, 0.2, 0.15)],
        rowHeights=[0.12 * inch],
    )
    strip.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), ACCENT),
                ("BACKGROUND", (1, 0), (1, 0), BLUE),
                ("BACKGROUND", (2, 0), (2, 0), CYAN),
                ("BACKGROUND", (3, 0), (3, 0), MAGENTA),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    return strip


def _section(story: list, kicker: str, title: str, styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph(kicker.upper(), styles["section_kicker"]))
    story.append(Paragraph(_rich(title), styles["section"]))
    story.append(
        HRFlowable(width="100%", thickness=0.9, color=RULE, spaceBefore=1, spaceAfter=10)
    )


def _stacked_bar(
    segments: list[tuple[str, float, colors.Color]], fonts: dict[str, str]
) -> Drawing:
    width = CONTENT_WIDTH
    height = 0.72 * inch
    drawing = Drawing(width, height)
    bar_y, bar_h = 27, 20
    total = sum(max(0.0, float(value)) for _, value, _ in segments) or 1.0
    x = 0.0
    for label, value, color in segments:
        seg_w = width * max(0.0, float(value)) / total
        if seg_w > 0:
            drawing.add(
                Rect(
                    x, bar_y, seg_w, bar_h,
                    fillColor=color, strokeColor=WHITE, strokeWidth=0.75,
                )
            )
            if seg_w > 0.62 * inch:
                drawing.add(
                    String(
                        x + seg_w / 2, bar_y + 6.5,
                        f"{label} {_fmt_pct(value)}",
                        fontName=fonts["bold"], fontSize=7.1,
                        fillColor=WHITE, textAnchor="middle",
                    )
                )
        x += seg_w
    drawing.add(Line(0, bar_y - 4, width, bar_y - 4, strokeColor=RULE, strokeWidth=0.6))
    drawing.add(
        String(
            0, 8, "0%", fontName=fonts["normal"], fontSize=7, fillColor=MUTED
        )
    )
    drawing.add(
        String(
            width, 8, "100%", fontName=fonts["normal"], fontSize=7,
            fillColor=MUTED, textAnchor="end",
        )
    )
    return drawing


def _legend_table(styles: dict[str, ParagraphStyle]) -> Table:
    cells = []
    for label in ("strong_ai", "mixed", "weak_ai", "human_like"):
        meta = LABEL_META[label]
        cells.append(
            Paragraph(
                f'<font backColor="{meta["mark"]}"><b>{meta["title"]}</b></font>',
                styles["cell_small"],
            )
        )
    legend = Table([cells], colWidths=[CONTENT_WIDTH / 4] * 4)
    legend.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, -1), PANEL),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, RULE),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return legend


def _highlight_markup(
    segment: str, segment_start: int, spans: list[tuple[int, int, str]]
) -> str:
    relevant: list[tuple[int, int, str]] = []
    for start, end, label in spans:
        rel_start = max(0, start - segment_start)
        rel_end = min(len(segment), end - segment_start)
        if rel_start < rel_end:
            relevant.append((rel_start, rel_end, label))
    relevant.sort()

    parts: list[str] = []
    cursor = 0
    for start, end, label in relevant:
        if start < cursor:
            continue
        if start > cursor:
            parts.append(_rich(segment[cursor:start]))
        meta = LABEL_META.get(label, LABEL_META["human_like"])
        parts.append(f'<font backColor="{meta["mark"]}">{_rich(segment[start:end])}</font>')
        cursor = end
    parts.append(_rich(segment[cursor:]))
    return "".join(parts)


def _is_heading(block: str) -> bool:
    stripped = block.strip()
    if not stripped:
        return False
    if stripped.startswith("#"):
        return True
    lines = [line for line in stripped.splitlines() if line.strip()]
    if len(lines) != 1:
        return False
    return (
        len(stripped) < 90
        and len(stripped.split()) <= 12
        and not re.search(r"[.!?,;:]$", stripped)
    )


def _paragraph_text_blocks(
    text: str, detection: dict[str, Any]
) -> list[dict[str, Any]]:
    provided = detection.get("paragraph_analysis") or []
    valid = bool(provided)
    for paragraph in provided:
        try:
            start = int(paragraph.get("start", -1))
            end = int(paragraph.get("end", -1))
        except (TypeError, ValueError):
            valid = False
            break
        body = paragraph.get("text", "")
        if start < 0 or end <= start or end > len(text) or text[start:end] != body:
            valid = False
            break
    if valid:
        return provided
    return split_paragraphs_with_offsets(text)


def _sentence_spans(detection: dict[str, Any], text: str) -> list[tuple[int, int, str]]:
    spans = []
    for sentence in detection.get("sentence_analysis") or []:
        try:
            start = int(sentence.get("start", -1))
            end = int(sentence.get("end", -1))
        except (TypeError, ValueError):
            continue
        if start < 0 or end <= start or end > len(text):
            continue
        if text[start:end] != sentence.get("text", ""):
            continue
        spans.append((start, end, str(sentence.get("label", "human_like"))))
    spans.sort()
    return spans


def _boxed(flowables: list, *, background: colors.Color = PANEL) -> Table:
    table = Table([[flowables]], colWidths=[CONTENT_WIDTH])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), background),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _footer_canvas(report_id: str, fonts: dict[str, str]):
    class NumberedCanvas(pdfcanvas.Canvas):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self._saved_page_states: list[dict[str, Any]] = []

        def showPage(self) -> None:  # noqa: N802 (reportlab API)
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self) -> None:
            total = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self._draw_footer(total)
                super().showPage()
            super().save()

        def _draw_footer(self, total: int) -> None:
            self.saveState()
            self.setStrokeColor(RULE)
            self.setLineWidth(0.6)
            self.line(MARGIN_X, 0.56 * inch, PAGE_WIDTH - MARGIN_X, 0.56 * inch)
            self.setFont(fonts["normal"], 7.2)
            self.setFillColor(MUTED)
            self.drawString(
                MARGIN_X,
                0.4 * inch,
                "Unified AI Humanizer  |  AI Content Detection Report",
            )
            self.setFillColor(FAINT)
            self.drawCentredString(PAGE_WIDTH / 2, 0.4 * inch, report_id)
            self.drawRightString(
                PAGE_WIDTH - MARGIN_X,
                0.4 * inch,
                f"Page {self.getPageNumber()} of {total}",
            )
            self.restoreState()

    return NumberedCanvas


def generate_detection_report_pdf(
    *,
    title: str,
    filename: str,
    text: str,
    detection: dict,
    report_id: str | None = None,
    analyzed_at: str | None = None,
) -> bytes:
    fonts = _register_fonts()
    styles = _build_styles()
    settings = get_settings()

    report_id = _safe_report_id(report_id)
    report_id = report_id or _safe_report_id(
        f"UAH-{datetime.now(timezone.utc).strftime('%Y%m%d')}-"
        f"{os.urandom(4).hex()}"
    )
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    analyzed_at = _fmt_dt(analyzed_at or detection.get("analyzed_at"), generated_at)

    ai = float(detection.get("ai_likelihood") or 0.0)
    human = float(detection.get("human_likelihood") or 0.0)
    mixed = float(detection.get("mixed_likelihood") or 0.0)
    classification = str(detection.get("classification") or "mixed_signals")
    cls_meta = CLASSIFICATION_META.get(classification, CLASSIFICATION_META["mixed_signals"])
    label_meta = LABEL_META[cls_meta["label"]]
    words = int(detection.get("word_count") or 0)
    sentences = int(detection.get("sentence_count") or 0)
    paragraphs = int(detection.get("paragraph_count") or 0)
    characters = int(detection.get("char_count") or 0)

    sentence_analysis = detection.get("sentence_analysis") or []
    paragraph_analysis = detection.get("paragraph_analysis") or []
    technical = detection.get("technical_analysis") or {}
    distribution = detection.get("sentence_label_distribution") or {}
    label_percentages = detection.get("sentence_label_percentages") or {}
    signals = detection.get("signals") or []
    limitations = detection.get("limitations") or []
    suggestions = detection.get("suggestions") or []
    document_name = filename or "pasted-text.txt"
    total_labeled = sum(int(distribution.get(key, 0)) for key in LABEL_META) or 0

    story: list[Any] = []

    # ------------------------------------------------------------------ cover
    story.append(_accent_strip())
    story.append(Spacer(1, 0.38 * inch))
    story.append(Paragraph("UNIFIED AI HUMANIZER", styles["cover_eyebrow"]))
    story.append(Paragraph(_rich(title or "AI Content Detection Report"), styles["cover_title"]))
    story.append(
        Paragraph(
            _rich(
                "A heuristic analysis of writing patterns, sentence-level signals, "
                "and structural indicators for editorial review."
            ),
            styles["cover_sub"],
        )
    )
    story.append(Spacer(1, 0.34 * inch))

    meta_rows = [
        ["Report ID", report_id],
        ["Document", document_name],
        ["Analysis date", analyzed_at],
        ["Generated", generated_at],
        ["Analyzer", f"{settings.app_name} v{settings.app_version}"],
    ]
    meta_table = Table(
        [
            [
                Paragraph(f"<b>{_rich(key)}</b>", styles["cell_muted"]),
                Paragraph(_rich(str(value)), styles["cell"]),
            ]
            for key, value in meta_rows
        ],
        colWidths=[1.35 * inch, CONTENT_WIDTH - 1.35 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PANEL),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 0.22 * inch))

    score_table = Table(
        [
            [
                Paragraph("AI-LIKE CONTENT", styles["stat_label"]),
                Paragraph("MORE HUMAN-LIKE", styles["stat_label"]),
            ],
            [
                Paragraph(_fmt_pct(ai), styles["score_ai"]),
                Paragraph(_fmt_pct(human), styles["score_human"]),
            ],
            [
                Paragraph("Overall heuristic estimate", styles["stat_label"]),
                Paragraph("Complement of the AI-like estimate", styles["stat_label"]),
            ],
        ],
        colWidths=[CONTENT_WIDTH / 2] * 2,
    )
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LABEL_META["strong_ai"]["bg"]),
                ("BACKGROUND", (1, 0), (1, -1), LABEL_META["human_like"]["bg"]),
                ("BOX", (0, 0), (0, -1), 0.6, LABEL_META["strong_ai"]["border"]),
                ("BOX", (1, 0), (1, -1), 0.6, LABEL_META["human_like"]["border"]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(score_table)
    story.append(Spacer(1, 0.12 * inch))

    stats_table = Table(
        [
            [
                Paragraph(str(words), styles["stat_value"]),
                Paragraph(str(sentences), styles["stat_value"]),
                Paragraph(str(paragraphs), styles["stat_value"]),
                Paragraph(str(characters), styles["stat_value"]),
            ],
            [
                Paragraph("WORDS", styles["stat_label"]),
                Paragraph("SENTENCES", styles["stat_label"]),
                Paragraph("PARAGRAPHS", styles["stat_label"]),
                Paragraph("CHARACTERS", styles["stat_label"]),
            ],
        ],
        colWidths=[CONTENT_WIDTH / 4] * 4,
    )
    stats_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PANEL),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(stats_table)
    story.append(Spacer(1, 0.16 * inch))

    cls_table = Table(
        [[Paragraph(f"Overall classification: <b>{cls_meta['title']}</b>", styles["cell_bold"])]],
        colWidths=[CONTENT_WIDTH],
    )
    cls_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), label_meta["bg"]),
                ("BOX", (0, 0), (-1, -1), 0.7, label_meta["border"]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(cls_table)
    story.append(Spacer(1, 0.16 * inch))
    story.append(
        _boxed(
            [
                Paragraph(
                    "<b>Important:</b> This report presents heuristic pattern indicators. "
                    "It does not prove AI or human authorship and must not be used as the "
                    "sole basis for academic, legal, or employment decisions.",
                    styles["box_body"],
                )
            ]
        )
    )
    story.append(PageBreak())

    # ------------------------------------------------------ executive summary
    _section(story, "Section 01", "Executive Summary", styles)
    story.append(Paragraph(_rich(str(detection.get("summary") or "")), styles["body"]))

    summary_table = Table(
        [
            [
                Paragraph("AI-LIKE", styles["stat_label"]),
                Paragraph("MORE HUMAN-LIKE", styles["stat_label"]),
                Paragraph("MIXED / UNCERTAIN SHARE", styles["stat_label"]),
            ],
            [
                Paragraph(_fmt_pct(ai), styles["score_ai"]),
                Paragraph(_fmt_pct(human), styles["score_human"]),
                Paragraph(_fmt_pct(mixed), styles["score_mixed"]),
            ],
            [
                Paragraph("Overall heuristic estimate", styles["stat_label"]),
                Paragraph("Complement of the AI-like estimate", styles["stat_label"]),
                Paragraph("Share of analyzed sentences labeled mixed", styles["stat_label"]),
            ],
        ],
        colWidths=[CONTENT_WIDTH / 3] * 3,
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LABEL_META["strong_ai"]["bg"]),
                ("BACKGROUND", (1, 0), (1, -1), LABEL_META["human_like"]["bg"]),
                ("BACKGROUND", (2, 0), (2, -1), LABEL_META["mixed"]["bg"]),
                ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 0.08 * inch))
    story.append(
        Paragraph(
            "The mixed/uncertain share describes sentence-level classifications. It is "
            "not a third probability and is not added to the two-way AI/human estimate.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.18 * inch))

    story.append(Paragraph("<b>Overall AI-like vs. human-like chart</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.03 * inch))
    story.append(
        _stacked_bar(
            [
                ("AI-like", ai, LABEL_META["strong_ai"]["bar"]),
                ("Human-like", human, LABEL_META["human_like"]["bar"]),
            ],
            fonts,
        )
    )
    story.append(Spacer(1, 0.14 * inch))

    story.append(Paragraph("<b>Sentence-level classification distribution</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.03 * inch))
    story.append(
        _stacked_bar(
            [
                (
                    LABEL_META["strong_ai"]["short"],
                    float(label_percentages.get("strong_ai", 0.0)),
                    LABEL_META["strong_ai"]["bar"],
                ),
                (
                    LABEL_META["weak_ai"]["short"],
                    float(label_percentages.get("weak_ai", 0.0)),
                    LABEL_META["weak_ai"]["bar"],
                ),
                (
                    LABEL_META["mixed"]["short"],
                    float(label_percentages.get("mixed", 0.0)),
                    LABEL_META["mixed"]["bar"],
                ),
                (
                    LABEL_META["human_like"]["short"],
                    float(label_percentages.get("human_like", 0.0)),
                    LABEL_META["human_like"]["bar"],
                ),
            ],
            fonts,
        )
    )
    story.append(Spacer(1, 0.06 * inch))
    story.append(
        Paragraph(
            "Distribution is computed from the sentence-level classifications shown "
            "later in this report. Counts may not add to exactly 100% due to rounding.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.18 * inch))

    distribution_rows = [
        [
            Paragraph("<b>Classification</b>", styles["cell_bold"]),
            Paragraph("<b>Sentences</b>", styles["cell_bold"]),
            Paragraph("<b>Share</b>", styles["cell_bold"]),
        ]
    ]
    for label in ("strong_ai", "weak_ai", "mixed", "human_like"):
        meta = LABEL_META[label]
        distribution_rows.append(
            [
                Paragraph(meta["title"], styles["cell"]),
                Paragraph(str(int(distribution.get(label, 0))), styles["cell"]),
                Paragraph(_fmt_pct(label_percentages.get(label, 0.0)), styles["cell"]),
            ]
        )
    distribution_rows.append(
        [
            Paragraph("<b>Total analyzed sentences</b>", styles["cell_bold"]),
            Paragraph(f"<b>{total_labeled or sentences}</b>", styles["cell_bold"]),
            Paragraph("<b>100.0%</b>", styles["cell_bold"]),
        ]
    )
    dist_table = Table(distribution_rows, colWidths=[3.6 * inch, 1.7 * inch, 1.75 * inch])
    dist_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PANEL),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [WHITE, colors.HexColor("#FAFBFE")]),
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EEF2F9")),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(dist_table)
    story.append(Spacer(1, 0.2 * inch))

    story.append(Paragraph("<b>Detected pattern families</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.04 * inch))
    if signals:
        signal_rows = [
            [
                Paragraph("<b>Signal family</b>", styles["cell_bold"]),
                Paragraph("<b>Matches</b>", styles["cell_bold"]),
                Paragraph("<b>Context excerpts</b>", styles["cell_bold"]),
            ]
        ]
        for signal in signals:
            examples = signal.get("examples") or []
            signal_rows.append(
                [
                    Paragraph(
                        _rich(str(signal.get("pattern", "")).replace("_", " ").title()),
                        styles["cell"],
                    ),
                    Paragraph(str(signal.get("count", 0)), styles["cell"]),
                    Paragraph(
                        _rich(" ... ".join(str(example) for example in examples[:2])),
                        styles["cell_small"],
                    ),
                ]
            )
        signal_table = Table(
            signal_rows, colWidths=[1.7 * inch, 0.8 * inch, 4.55 * inch]
        )
        signal_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PANEL),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, colors.HexColor("#FAFBFE")]),
                    ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(signal_table)
    else:
        story.append(
            Paragraph(
                "No tracked AI-writing pattern family matched this document.",
                styles["body"],
            )
        )
    story.append(Spacer(1, 0.18 * inch))

    story.append(Paragraph("<b>Detection methodology</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.03 * inch))
    story.append(
        Paragraph(
            _rich(
                "The analyzer applies a fixed dictionary of ten regex-based AI-tell families: "
                "chatbot residue, significance inflation, AI-favoured vocabulary, staged "
                "openers, \u201cnot X but Y\u201d contrasts, rule-of-three listing, vague attribution, "
                "filler transitions, passive-voice hints, and em-dash usage. Overall "
                "AI-likelihood combines signal density per 100 words with weight bonuses for "
                "the strongest families. Sentences are scored independently with the same "
                "patterns and fixed thresholds (65+ strong, 35+ mixed, 15+ weak, otherwise "
                "human-like). Paragraph scores are word-weighted averages of their sentence "
                "scores. Technical metrics are computed directly from the submitted text."
            ),
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.1 * inch))
    story.append(
        _boxed(
            [
                Paragraph(
                    "<b>Disclaimer:</b> These results are heuristic pattern indicators, not "
                    "scientific authorship verification. Formal, template-like, or repetitive "
                    "human writing can produce false positives, while edited or carefully "
                    "prompted AI text can produce false negatives.",
                    styles["box_body"],
                )
            ],
            background=colors.HexColor("#FFF8E8"),
        )
    )
    story.append(PageBreak())

    # ------------------------------------------------------ original content
    _section(story, "Section 02", "Complete Original Content", styles)
    story.append(
        Paragraph(
            "The complete submitted content is reproduced below. Color highlighting marks "
            "the exact sentence segments classified by the analyzer.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.08 * inch))
    story.append(_legend_table(styles))
    story.append(Spacer(1, 0.14 * inch))

    spans = _sentence_spans(detection, text)
    blocks = _paragraph_text_blocks(text, detection)
    if not text.strip():
        story.append(
            Paragraph("No source text was supplied with this report.", styles["body"])
        )
    for block in blocks:
        body = block.get("text", "")
        start = int(block.get("start", 0))
        if not body:
            continue
        markup = _highlight_markup(body, start, spans)
        style = styles["source_head"] if _is_heading(body) else styles["source"]
        story.append(Paragraph(markup, style))
        story.append(Spacer(1, 0.06 * inch))

    story.append(Spacer(1, 0.1 * inch))
    story.append(
        Paragraph(
            "Legend: red = strong AI-like pattern; blue = weak AI signals; "
            "yellow = mixed/uncertain; green = more human-like.",
            styles["small"],
        )
    )
    story.append(PageBreak())

    # --------------------------------------------------------- sentence view
    _section(story, "Section 03", "Sentence-by-Sentence Analysis", styles)
    story.append(
        Paragraph(
            f"All {len(sentence_analysis)} analyzed sentences are listed in document order. "
            "No sentence text is truncated. Scores are independent heuristic estimates.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.12 * inch))
    if not sentence_analysis:
        story.append(Paragraph("No sentence-level analysis was supplied.", styles["body"]))
    for position, sentence in enumerate(sentence_analysis, start=1):
        label = str(sentence.get("label", "human_like"))
        meta = LABEL_META.get(label, LABEL_META["human_like"])
        score = _fmt_pct(sentence.get("ai_likelihood", 0))
        header = Table(
            [
                [
                    Paragraph(f"<b>#{position}</b>", styles["cell_muted"]),
                    Paragraph(f"<b>{meta['title']}</b>", styles[f"badge_{label}"]),
                    Paragraph(
                        f"Paragraph {int(sentence.get('paragraph_index', 0)) + 1}",
                        styles["cell_muted"],
                    ),
                    Paragraph(f"<b>{score}</b>", styles["cell_muted"]),
                ]
            ],
            colWidths=[0.5 * inch, 2.6 * inch, 2.55 * inch, 1.4 * inch],
        )
        header.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, 0), PANEL),
                    ("BACKGROUND", (1, 0), (1, 0), meta["bg"]),
                    ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING", (0, 0), (-1, -1), 3.5),
                ]
            )
        )
        story.append(header)
        story.append(Spacer(1, 0.03 * inch))
        story.append(Paragraph(_rich(str(sentence.get("text", ""))), styles["body_tight"]))
        signals_for_sentence = sentence.get("signals") or []
        if signals_for_sentence:
            friendly = ", ".join(
                str(signal).replace("_", " ") for signal in signals_for_sentence
            )
            story.append(
                Paragraph(f"<b>Signals:</b> {_rich(friendly)}", styles["cell_small"])
            )
        explanation = sentence.get("explanation")
        if explanation:
            story.append(Paragraph(_rich(str(explanation)), styles["small"]))
        story.append(Spacer(1, 0.04 * inch))
        story.append(
            HRFlowable(width="100%", thickness=0.4, color=RULE, spaceBefore=1, spaceAfter=6)
        )
    story.append(PageBreak())

    # -------------------------------------------------------- paragraph view
    _section(story, "Section 04", "Paragraph Analysis", styles)
    story.append(
        Paragraph(
            "Paragraph classifications are word-weighted averages of the sentence scores "
            "within each paragraph.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.12 * inch))
    if not paragraph_analysis:
        story.append(
            Paragraph("No paragraph-level analysis was supplied.", styles["body"])
        )
    for position, paragraph in enumerate(paragraph_analysis, start=1):
        label = str(paragraph.get("label", "human_like"))
        meta = LABEL_META.get(label, LABEL_META["human_like"])
        header = Table(
            [
                [
                    Paragraph(f"<b>Paragraph {position}</b>", styles["sentence_head"]),
                    Paragraph(f"<b>{meta['title']}</b>", styles[f"badge_{label}"]),
                    Paragraph(
                        f"{int(paragraph.get('sentence_count', 0))} sentence(s)  |  "
                        f"{int(paragraph.get('word_count', 0))} words  |  "
                        f"{_fmt_pct(paragraph.get('ai_likelihood', 0))}",
                        styles["cell_muted"],
                    ),
                ]
            ],
            colWidths=[1.45 * inch, 2.2 * inch, 3.4 * inch],
        )
        header.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (1, 0), (1, 0), meta["bg"]),
                    ("BOX", (0, 0), (-1, -1), 0.4, RULE),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(header)
        story.append(Spacer(1, 0.04 * inch))
        story.append(Paragraph(_rich(str(paragraph.get("text", ""))), styles["body_tight"]))
        paragraph_signals = paragraph.get("signals") or []
        if paragraph_signals:
            story.append(
                Paragraph(
                    "<b>Signals:</b> "
                    + _rich(", ".join(str(sig).replace("_", " ") for sig in paragraph_signals)),
                    styles["cell_small"],
                )
            )
        explanation = paragraph.get("explanation")
        if explanation:
            story.append(Paragraph(_rich(str(explanation)), styles["small"]))
        story.append(Spacer(1, 0.04 * inch))
        story.append(
            HRFlowable(width="100%", thickness=0.4, color=RULE, spaceBefore=1, spaceAfter=6)
        )
    story.append(PageBreak())

    # ------------------------------------------------------- technical view
    _section(story, "Section 05", "Technical Analysis", styles)
    story.append(
        Paragraph(
            "Every metric below is computed directly from the submitted text. Metrics "
            "that require more data are explicitly marked unavailable rather than estimated.",
            styles["small"],
        )
    )
    story.append(Spacer(1, 0.12 * inch))

    rows: list[list[Any]] = [
        [
            Paragraph("<b>Metric</b>", styles["cell_bold"]),
            Paragraph("<b>Value</b>", styles["cell_bold"]),
            Paragraph("<b>Definition</b>", styles["cell_bold"]),
        ]
    ]

    def add_metric(name: str, value: str, definition: str) -> None:
        rows.append(
            [
                Paragraph(_rich(name), styles["cell"]),
                Paragraph(_rich(value), styles["cell_bold"]),
                Paragraph(_rich(definition), styles["cell_small"]),
            ]
        )

    if technical:
        if "total_word_count" in technical:
            add_metric("Total words", str(technical.get("total_word_count", 0)), "Whitespace-delimited word tokens detected in the text.")
        if "unique_word_count" in technical:
            add_metric("Unique words", str(technical.get("unique_word_count", 0)), "Distinct case-insensitive word tokens.")
        diversity = technical.get("vocabulary_diversity_percent")
        if diversity is None:
            add_metric(
                "Vocabulary diversity (type-token ratio)",
                "Not available",
                "Requires at least 20 word tokens; marked unavailable when the sample is too short.",
            )
        else:
            add_metric(
                "Vocabulary diversity (type-token ratio)",
                f"{_fmt_num(diversity, 2)}%",
                f"Unique words divided by total words ({technical.get('unique_word_count', 0)} / {technical.get('total_word_count', 0)}).",
            )
        if "mean_sentence_length_words" in technical:
            add_metric("Mean sentence length", f"{_fmt_num(technical.get('mean_sentence_length_words'), 2)} words", "Average word count across analyzed sentences.")
        if "sentence_length_stdev_words" in technical:
            add_metric("Sentence length standard deviation", f"{_fmt_num(technical.get('sentence_length_stdev_words'), 2)} words", "Population standard deviation of sentence word counts.")
        if "sentence_length_cv" in technical:
            add_metric(
                "Sentence length variation (coefficient of variation)",
                _fmt_num(technical.get("sentence_length_cv"), 3),
                "Standard deviation divided by mean sentence length. Values closer to 0 indicate uniform sentence length; higher values indicate greater variation.",
            )
        if "min_sentence_length_words" in technical or "max_sentence_length_words" in technical:
            add_metric(
                "Shortest / longest sentence",
                f"{technical.get('min_sentence_length_words', 0)} / {technical.get('max_sentence_length_words', 0)} words",
                "Minimum and maximum sentence word counts.",
            )
        if "mean_paragraph_length_words" in technical:
            add_metric("Mean paragraph length", f"{_fmt_num(technical.get('mean_paragraph_length_words'), 2)} words", "Total words divided by the number of paragraphs.")
        if "em_dash_count" in technical:
            add_metric("Em dash count", str(technical.get("em_dash_count", 0)), "Literal em dash (—) characters.")
        if "double_hyphen_count" in technical:
            add_metric("Double hyphen count", str(technical.get("double_hyphen_count", 0)), "Occurrences of consecutive hyphens (--).")
        if "exclamation_count" in technical:
            add_metric("Exclamation marks", str(technical.get("exclamation_count", 0)), "Literal '!' characters.")
        if "question_count" in technical:
            add_metric("Question marks", str(technical.get("question_count", 0)), "Literal '?' characters.")
        if "comma_count" in technical:
            add_metric("Commas", str(technical.get("comma_count", 0)), "Literal ',' characters.")

    if len(rows) == 1:
        story.append(Paragraph("No technical metrics were supplied.", styles["body"]))
    else:
        metrics_table = Table(rows, colWidths=[2.2 * inch, 1.15 * inch, 3.7 * inch])
        metrics_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), PANEL),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, colors.HexColor("#FAFBFE")]),
                    ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4.5),
                ]
            )
        )
        story.append(metrics_table)

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("<b>Repetition and pattern observations</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.05 * inch))

    repeated_phrases = technical.get("repeated_phrases") or []
    if repeated_phrases:
        phrase_text = "; ".join(
            f"\u201c{item.get('phrase', '')}\u201d ({item.get('count', 0)}x)"
            for item in repeated_phrases[:10]
        )
        story.append(
            Paragraph(
                "<b>Repeated 2–3 word phrases:</b> " + _rich(phrase_text),
                styles["box_body"],
            )
        )
    else:
        story.append(
            Paragraph(
                "<b>Repeated 2–3 word phrases:</b> none detected.",
                styles["box_body"],
            )
        )

    repeated_transitions = technical.get("repeated_transitions") or []
    if repeated_transitions:
        transition_text = "; ".join(
            f"\u201c{item.get('transition', '')}\u201d ({item.get('count', 0)}x)"
            for item in repeated_transitions[:10]
        )
        story.append(
            Paragraph(
                "<b>Transition-word usage:</b> " + _rich(transition_text),
                styles["box_body"],
            )
        )
    else:
        story.append(
            Paragraph(
                "<b>Transition-word usage:</b> none of the tracked transition words were found.",
                styles["box_body"],
            )
        )

    repeated_openers = technical.get("repeated_sentence_openers") or []
    if repeated_openers:
        opener_text = "; ".join(
            f"\u201c{item.get('word', '')}\u201d ({item.get('count', 0)}x)"
            for item in repeated_openers[:10]
        )
        story.append(
            Paragraph(
                "<b>Repeated sentence openers:</b> " + _rich(opener_text),
                styles["box_body"],
            )
        )
    else:
        story.append(
            Paragraph(
                "<b>Repeated sentence openers:</b> no opener word occurs in two or more sentences.",
                styles["box_body"],
            )
        )

    story.append(Spacer(1, 0.12 * inch))
    story.append(
        Paragraph(
            "Technical metrics describe surface-level text properties only. They do not "
            "constitute evidence of authorship by themselves.",
            styles["small"],
        )
    )

    if suggestions:
        story.append(Spacer(1, 0.16 * inch))
        story.append(Paragraph("<b>Editorial suggestions</b>", styles["cell_bold"]))
        story.append(Spacer(1, 0.04 * inch))
        for suggestion in suggestions:
            story.append(
                Paragraph(f"\u2022  {_rich(str(suggestion))}", styles["box_body"])
            )
    story.append(PageBreak())

    # ------------------------------------------------------------ conclusion
    _section(story, "Section 06", "Conclusion & Review Notes", styles)
    story.append(Paragraph(_rich(str(detection.get("summary") or "")), styles["body"]))

    observations: list[str] = []
    if total_labeled:
        for label in ("strong_ai", "mixed", "weak_ai", "human_like"):
            count = int(distribution.get(label, 0))
            pct = float(label_percentages.get(label, 0.0))
            observations.append(
                f"{count} of {total_labeled} sentences ({pct:.1f}%) were classified as "
                f"{LABEL_META[label]['title'].lower()}."
            )
    if signals:
        top = sorted(signals, key=lambda item: item.get("count", 0), reverse=True)[:3]
        top_text = ", ".join(
            f"{str(item.get('pattern', '')).replace('_', ' ')} ({item.get('count', 0)})"
            for item in top
        )
        observations.append(f"Most frequent tracked signal families: {top_text}.")
    cv = technical.get("sentence_length_cv")
    if cv is not None:
        observations.append(
            f"Sentence-length variation (coefficient of variation) is {_fmt_num(cv, 3)}; "
            "lower values indicate more uniform sentence construction."
        )
    diversity = technical.get("vocabulary_diversity_percent")
    if diversity is not None:
        observations.append(
            f"Vocabulary diversity (type-token ratio) is {_fmt_num(diversity, 2)}%, "
            "measured from unique words over total words."
        )

    if observations:
        story.append(Paragraph("<b>Key observations</b>", styles["cell_bold"]))
        story.append(Spacer(1, 0.04 * inch))
        for observation in observations:
            story.append(Paragraph(f"\u2022  {_rich(observation)}", styles["box_body"]))
        story.append(Spacer(1, 0.14 * inch))

    story.append(Paragraph("<b>Detection limitations</b>", styles["cell_bold"]))
    story.append(Spacer(1, 0.04 * inch))
    for limitation in limitations:
        story.append(Paragraph(f"\u2022  {_rich(str(limitation))}", styles["box_body"]))

    story.append(Spacer(1, 0.18 * inch))
    story.append(
        _boxed(
            [
                Paragraph("<b>Final disclaimer</b>", styles["cell_bold"]),
                Paragraph(
                    "This document reports estimated heuristic patterns, not verified "
                    "authorship. It should be treated as one review signal among many, "
                    "and it should not be used as the sole basis for academic misconduct "
                    "findings, legal claims, or employment decisions. Human review, "
                    "context, and domain expertise remain essential.",
                    styles["box_body"],
                ),
            ],
            background=colors.HexColor("#FFF8E8"),
        )
    )
    story.append(Spacer(1, 0.28 * inch))

    closing_meta = Table(
        [
            [
                Paragraph("<b>Report ID</b>", styles["cell_muted"]),
                Paragraph(_rich(report_id), styles["cell"]),
            ],
            [
                Paragraph("<b>Analysis timestamp</b>", styles["cell_muted"]),
                Paragraph(_rich(analyzed_at), styles["cell"]),
            ],
            [
                Paragraph("<b>Report generated</b>", styles["cell_muted"]),
                Paragraph(_rich(generated_at), styles["cell"]),
            ],
            [
                Paragraph("<b>Analyzer version</b>", styles["cell_muted"]),
                Paragraph(
                    _rich(f"{settings.app_name} v{settings.app_version}"),
                    styles["cell"],
                ),
            ],
        ],
        colWidths=[1.7 * inch, CONTENT_WIDTH - 1.7 * inch],
    )
    closing_meta.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PANEL),
                ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(closing_meta)
    story.append(Spacer(1, 0.2 * inch))
    story.append(
        Paragraph(
            "— End of report —",
            ParagraphStyle(
                "EndMark",
                parent=styles["small"],
                alignment=TA_CENTER,
                textColor=FAINT,
            ),
        )
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=0.65 * inch,
        bottomMargin=0.78 * inch,
        title=title or "AI Content Detection Report",
        author=settings.app_name,
        subject="Heuristic AI content detection report",
    )
    doc.build(story, canvasmaker=_footer_canvas(report_id, fonts))
    return buf.getvalue()
