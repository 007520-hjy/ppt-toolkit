"""
Exporter — Professional slide rendering with python-pptx.
Redesigned for modern, visually appealing presentations.
"""
import textwrap

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

from engine.style_manager import (
    build_style_context,
    apply_text_style,
    apply_slide_background,
    apply_accent_bar,
    parse_color,
)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def export_pptx(scene, title, slides, style, output_path):
    """Main entry point."""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    ctx = build_style_context(
        color_id=style.get("color", "deep-blue"),
        font_id=style.get("font", "yahei"),
        shape_id=style.get("shape", "rounded"),
        density_id=style.get("density", "moderate"),
    )

    for i, slide_data in enumerate(slides):
        slide_type = slide_data.get("type", "content")
        layout_id = slide_data.get("layout", "")
        slide_title = slide_data.get("title", "")
        content = slide_data.get("content", {})

        if slide_type == "cover":
            _build_cover(prs, slide_title, content, layout_id, ctx)
        elif slide_type == "content":
            _build_content(prs, slide_title, content, layout_id, ctx)
        elif slide_type == "data":
            _build_data(prs, slide_title, content, layout_id, ctx)
        elif slide_type == "end":
            _build_end(prs, slide_title, content, layout_id, ctx)

        # Page number (skip cover)
        if i > 0:
            _add_page_number(prs.slides[-1], i, len(slides) - 1, ctx)

    prs.save(output_path)


# ── Helpers ─────────────────────────────────────────────

def _add_blank_slide(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def _round_rect(slide, left, top, width, height, fill_color, ctx, corner=True):
    """Add a rectangle, optionally rounded."""
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if corner else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    return shape


def _textbox(slide, left, top, width, height, text, ctx,
             size=None, bold=False, color=None, align=PP_ALIGN.LEFT,
             font_name=None):
    """Add a styled text box. Returns the text frame for further use."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = str(text) if text else ""

    if font_name:
        run.font.name = font_name
    else:
        run.font.name = ctx["fonts"]["title_font"] if bold else ctx["fonts"]["body_font"]

    run.font.size = size or ctx["body_size"]
    run.font.bold = bold
    run.font.color.rgb = color if color else ctx["text_rgb"]
    return tf


def _multiline_textbox(slide, left, top, width, height, lines, ctx,
                       bullet=True, size=None, color=None, line_spacing=Pt(28)):
    """Add multiple lines of styled text with optional bullets."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = line_spacing
        run = p.add_run()
        prefix = "• " if bullet else ""
        run.text = f"{prefix}{line}"
        run.font.name = ctx["fonts"]["body_font"]
        run.font.size = size or Pt(16)
        run.font.color.rgb = color if color else ctx["text_rgb"]
    return txBox


def _add_page_number(slide, current, total, ctx):
    """Subtle page number bottom-right."""
    _textbox(slide,
        Inches(11.8), Inches(7.0), Inches(1.2), Inches(0.35),
        f"{current} / {total}", ctx,
        size=Pt(10), color=parse_color("#94A3B8"), align=PP_ALIGN.RIGHT)


# ── Cover Slides ────────────────────────────────────────

def _build_cover(prs, title, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    subtitle = content.get("subtitle", "")
    density = ctx["density"].get("bg_style", "accent_bar")

    if layout_id == "cover-full":
        # Full-color left panel + title
        _round_rect(slide, 0, 0, Inches(7.2), SLIDE_H, ctx["primary_rgb"], ctx, corner=False)
        # Decorative circle
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL,
            Inches(5.5), Inches(-1.5), Inches(4), Inches(4))
        circle.fill.solid()
        circle.fill.fore_color.rgb = ctx["secondary_rgb"]
        circle.line.fill.background()
        circle.fill.fore_color.brightness = 0.0
        # Title on dark
        _textbox(slide, Inches(0.8), Inches(2.2), Inches(5.8), Inches(2.5),
                 title, ctx, size=Pt(42), bold=True, color=ctx["dark_text_rgb"])
        if subtitle:
            _textbox(slide, Inches(0.8), Inches(4.8), Inches(5.5), Inches(0.8),
                     subtitle, ctx, size=Pt(20), color=ctx["dark_text_rgb"])
        # Accent line
        _round_rect(slide, Inches(0.8), Inches(1.8), Inches(1.5), Inches(0.06),
                    ctx["accent_rgb"], ctx, corner=False)

    elif layout_id == "cover-left":
        # Clean left-aligned with thick accent bar
        _round_rect(slide, Inches(0.8), Inches(1.8), Inches(0.08), Inches(3.5),
                    ctx["accent_rgb"], ctx, corner=False)
        _textbox(slide, Inches(1.3), Inches(2.0), Inches(9), Inches(2.5),
                 title, ctx, size=Pt(44), bold=True)
        if subtitle:
            _textbox(slide, Inches(1.3), Inches(4.6), Inches(9), Inches(0.8),
                     subtitle, ctx, size=Pt(20), color=parse_color("#64748B"))
        # Bottom decorative strip
        if density == "rich":
            _round_rect(slide, 0, Inches(6.8), SLIDE_W, Inches(0.08),
                        ctx["light_bg_rgb"], ctx, corner=False)

    else:  # cover-center
        # Classic centered with bold accent
        if density != "minimal":
            _round_rect(slide, Inches(0.8), Inches(0), Inches(0.06), SLIDE_H,
                        ctx["accent_rgb"], ctx, corner=False)
        _textbox(slide, Inches(2), Inches(2.4), Inches(9.3), Inches(2.5),
                 title, ctx, size=Pt(44), bold=True, align=PP_ALIGN.CENTER)
        if subtitle:
            _textbox(slide, Inches(2.5), Inches(5.0), Inches(8.3), Inches(0.8),
                     subtitle, ctx, size=Pt(20), color=parse_color("#64748B"), align=PP_ALIGN.CENTER)
        # Bottom bar
        _round_rect(slide, Inches(5.7), Inches(6.2), Inches(2), Inches(0.06),
                    ctx["accent_rgb"], ctx, corner=False)


# ── Content Slides ──────────────────────────────────────

def _build_content(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    body = content.get("body", "")
    lines = [l.strip() for l in body.split("\n") if l.strip()]

    # ── PAGE HEADER (all content layouts share this) ──
    _textbox(slide, Inches(0.8), Inches(0.5), Inches(11.5), Inches(0.6),
             heading, ctx, size=Pt(30), bold=True)
    # Accent underline for heading
    _round_rect(slide, Inches(0.8), Inches(1.15), Inches(1.2), Inches(0.06),
                ctx["accent_rgb"], ctx, corner=False)

    if layout_id == "content-left-right":
        # Two-column: text left, decorative panel right
        _multiline_textbox(slide, Inches(0.8), Inches(1.6), Inches(6.2), Inches(5.2),
                           lines, ctx, bullet=True, size=Pt(16))
        # Right accent panel
        _round_rect(slide, Inches(8.0), Inches(1.6), Inches(4.8), Inches(5.0),
                    ctx["light_bg_rgb"], ctx, corner=True)
        # Decorative element in panel
        _round_rect(slide, Inches(9.5), Inches(3.2), Inches(1.8), Inches(1.8),
                    ctx["accent_rgb"], ctx, corner=True)

    elif layout_id == "content-cards":
        cards_per_row = min(len(lines), 3) if len(lines) <= 3 else (2 if len(lines) <= 4 else 3)
        for i, line in enumerate(lines[:6]):
            row = i // cards_per_row
            col = i % cards_per_row
            n = float(cards_per_row)
            card_w = Inches(12.0 / n - 0.3)
            left = Inches(0.8 + col * (12.0 / n))
            top = Inches(1.6 + row * 2.6)
            # Card
            _round_rect(slide, left, top, card_w, Inches(2.2),
                        ctx["light_bg_rgb"], ctx, corner=True)
            # Card accent top bar
            _round_rect(slide, left, top, card_w, Inches(0.06),
                        ctx["accent_rgb"] if i % 2 == 0 else ctx["primary_rgb"],
                        ctx, corner=False)
            # Number
            _textbox(slide, left + Inches(0.3), top + Inches(0.3), Inches(0.5), Inches(0.5),
                     str(i + 1), ctx, size=Pt(14), bold=True,
                     color=ctx["accent_rgb"] if i % 2 == 0 else ctx["primary_rgb"])
            # Text
            _textbox(slide, left + Inches(0.9), top + Inches(0.3),
                     card_w - Inches(1.2), Inches(1.6),
                     line, ctx, size=Pt(15))

    elif layout_id == "content-timeline":
        start_y = Inches(1.8)
        spacing = Inches(0.85)
        for i, line in enumerate(lines[:8]):
            y = start_y + i * spacing
            # Vertical line
            if i < len(lines) - 1:
                ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                    Inches(1.5), y + Inches(0.35), Inches(0.03), spacing)
                ln.fill.solid()
                ln.fill.fore_color.rgb = ctx["secondary_rgb"]
                ln.line.fill.background()
            # Circle dot
            dot = slide.shapes.add_shape(MSO_SHAPE.OVAL,
                Inches(1.36), y + Inches(0.08), Inches(0.3), Inches(0.3))
            dot.fill.solid()
            dot.fill.fore_color.rgb = ctx["accent_rgb"]
            dot.line.fill.background()
            # Text
            _textbox(slide, Inches(2.1), y, Inches(10), Inches(0.7),
                     line, ctx, size=Pt(16))

    else:  # content-top-bottom (default)
        # Clean vertical layout with accent left bar
        _round_rect(slide, Inches(0.72), Inches(1.5), Inches(0.08), SLIDE_H - Inches(1.5),
                    ctx["accent_rgb"], ctx, corner=False)
        _multiline_textbox(slide, Inches(1.2), Inches(1.5), Inches(11.2), Inches(5.2),
                           lines, ctx, bullet=True, size=Pt(16))


# ── Data Slides ─────────────────────────────────────────

def _build_data(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    items_text = content.get("items", "")
    items = _parse_kv_items(items_text)

    # Header
    _textbox(slide, Inches(0.8), Inches(0.5), Inches(11.5), Inches(0.6),
             heading, ctx, size=Pt(30), bold=True)
    _round_rect(slide, Inches(0.8), Inches(1.15), Inches(1.2), Inches(0.06),
                ctx["accent_rgb"], ctx, corner=False)

    if layout_id == "data-bar":
        numeric = [(l, v) for l, v in items if isinstance(v, (int, float))]
        max_val = max([v for _, v in numeric], default=1)
        for i, (label, value) in enumerate(items[:8]):
            y = Inches(1.6 + i * 0.72)
            _textbox(slide, Inches(0.8), y, Inches(2.8), Inches(0.45),
                     label, ctx, size=Pt(14), bold=True, align=PP_ALIGN.RIGHT)
            # Bar bg
            _round_rect(slide, Inches(3.8), y + Inches(0.05), Inches(7.5), Inches(0.35),
                        ctx["light_bg_rgb"], ctx, corner=False)
            # Bar fill
            if isinstance(value, (int, float)):
                bar_w = int(Inches(7.5) * (value / max_val)) if max_val > 0 else Inches(1)
                _round_rect(slide, Inches(3.8), y + Inches(0.05), bar_w, Inches(0.35),
                            ctx["accent_rgb"] if i % 2 == 0 else ctx["primary_rgb"],
                            ctx, corner=False)
            _textbox(slide, Inches(11.5), y, Inches(1.5), Inches(0.45),
                     str(value), ctx, size=Pt(14), bold=True)

    elif layout_id == "data-table":
        rows = min(len(items) + 1, 10)
        tbl = slide.shapes.add_table(rows, 2, Inches(1.0), Inches(1.6),
                                     Inches(11.3), Inches(0.45 * rows))
        table = tbl.table
        table.columns[0].width = Inches(6)
        table.columns[1].width = Inches(5.3)
        # Header row
        for j, h in enumerate(["指标", "数据"]):
            cell = table.cell(0, j)
            cell.text = h
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for run in p.runs:
                    run.font.name = ctx["fonts"]["title_font"]
                    run.font.size = Pt(14)
                    run.font.bold = True
                    run.font.color.rgb = ctx["dark_text_rgb"]
            cell.fill.solid()
            cell.fill.fore_color.rgb = ctx["primary_rgb"]
        # Data rows
        for i, (label, value) in enumerate(items[:9]):
            for j, txt in enumerate([label, str(value)]):
                cell = table.cell(i + 1, j)
                cell.text = txt
                for p in cell.text_frame.paragraphs:
                    p.alignment = PP_ALIGN.CENTER if j == 1 else PP_ALIGN.LEFT
                    for run in p.runs:
                        run.font.name = ctx["fonts"]["body_font"]
                        run.font.size = Pt(13)
                        run.font.color.rgb = ctx["text_rgb"]
                if i % 2 == 0:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = ctx["light_bg_rgb"]

    else:  # data-metrics
        n = len(items[:8])
        cols = min(n, 4)
        for i, (label, value) in enumerate(items[:8]):
            row = i // cols
            col = i % cols
            left = Inches(0.8 + col * 3.05)
            top = Inches(1.8 + row * 2.6)
            # Card bg
            _round_rect(slide, left, top, Inches(2.7), Inches(2.2),
                        ctx["light_bg_rgb"], ctx, corner=True)
            # Value — large
            _textbox(slide, left, top + Inches(0.3), Inches(2.7), Inches(1.2),
                     str(value), ctx, size=Pt(36), bold=True,
                     color=ctx["accent_rgb"], align=PP_ALIGN.CENTER)
            # Label
            _textbox(slide, left, top + Inches(1.5), Inches(2.7), Inches(0.5),
                     label, ctx, size=Pt(14), color=parse_color("#64748B"),
                     align=PP_ALIGN.CENTER)


def _parse_kv_items(text):
    """Parse 'label: value' lines."""
    items = []
    for line in str(text).split("\n"):
        line = line.strip()
        if not line:
            continue
        sep_idx = -1
        for sep in ["：", ":"]:
            idx = line.find(sep)
            if idx > 0 and (sep_idx < 0 or idx < sep_idx):
                sep_idx = idx
        if sep_idx > 0:
            label = line[:sep_idx].strip()
            value_str = line[sep_idx + 1:].strip()
        else:
            label = line
            value_str = ""
        try:
            value = float(value_str.replace(",", "").replace("万", "0000").replace("亿", "00000000"))
        except ValueError:
            value = value_str
        items.append((label, value))
    return items


# ── End Slides ──────────────────────────────────────────

def _build_end(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    contact = content.get("contact", "")
    author = content.get("author", "")

    if layout_id == "end-split":
        # Two-panel ending
        _round_rect(slide, 0, 0, Inches(6.5), SLIDE_H, ctx["primary_rgb"], ctx, corner=False)
        _textbox(slide, Inches(0.8), Inches(2.5), Inches(5), Inches(2),
                 heading, ctx, size=Pt(48), bold=True, color=ctx["dark_text_rgb"])
        footer = "\n".join([t for t in [author, contact] if t])
        if footer:
            _textbox(slide, Inches(0.8), Inches(4.8), Inches(5), Inches(1.5),
                     footer, ctx, size=Pt(16), color=ctx["dark_text_rgb"])
        # Right side decoration
        _round_rect(slide, Inches(8.5), Inches(2.0), Inches(2.5), Inches(2.5),
                    ctx["light_bg_rgb"], ctx, corner=True)

    else:  # end-center
        # Clean centered thank you
        _textbox(slide, Inches(2), Inches(2.2), Inches(9.3), Inches(2),
                 heading, ctx, size=Pt(52), bold=True, align=PP_ALIGN.CENTER)
        # Decorative line
        _round_rect(slide, Inches(5.7), Inches(4.2), Inches(2), Inches(0.06),
                    ctx["accent_rgb"], ctx, corner=False)
        footer = " · ".join([t for t in [author, contact] if t])
        if footer:
            _textbox(slide, Inches(2.5), Inches(4.6), Inches(8.3), Inches(0.8),
                     footer, ctx, size=Pt(16), color=parse_color("#64748B"),
                     align=PP_ALIGN.CENTER)
        # Bottom band
        _round_rect(slide, 0, Inches(6.8), SLIDE_W, Inches(0.06),
                    ctx["light_bg_rgb"], ctx, corner=False)
