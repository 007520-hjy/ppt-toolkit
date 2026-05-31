"""
Exporter — takes slide objects + style context and renders a .pptx file
using python-pptx.
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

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
    """Main entry point. Build a .pptx from slide data and style config."""
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    ctx = build_style_context(
        color_id=style.get("color", "deep-blue"),
        font_id=style.get("font", "yahei"),
        shape_id=style.get("shape", "rounded"),
        density_id=style.get("density", "moderate"),
    )

    for slide_data in slides:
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

    prs.save(output_path)


def _add_blank_slide(prs):
    """Add a blank slide."""
    layout = prs.slide_layouts[6]
    return prs.slides.add_slide(layout)


def _add_textbox(slide, left, top, width, height, text, ctx,
                 is_title=False, is_heading=False, on_dark=False,
                 alignment=PP_ALIGN.LEFT):
    """Add a text box with styled text."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = alignment
    run = p.add_run()
    run.text = str(text) if text else ""
    apply_text_style(run, ctx, is_title=is_title, is_heading=is_heading, on_dark=on_dark)
    return txBox


def _add_bullet_textbox(slide, left, top, width, height, text, ctx):
    """Add a text box with bullet-pointed lines."""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    lines = [l.strip() for l in str(text).split("\n") if l.strip()]
    for i, line in enumerate(lines):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_after = Pt(8)
        run = p.add_run()
        run.text = f"• {line}"
        apply_text_style(run, ctx, is_heading=False)
    return txBox


# --- Cover slides ---

def _build_cover(prs, title, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    subtitle = content.get("subtitle", "")

    if layout_id == "cover-full":
        shape = slide.shapes.add_shape(1, 0, 0, Inches(8), SLIDE_H)
        shape.fill.solid()
        shape.fill.fore_color.rgb = ctx["primary_rgb"]
        shape.line.fill.background()
        _add_textbox(slide, Inches(0.8), Inches(2.5), Inches(6.5), Inches(2),
                     title, ctx, is_title=True, on_dark=True)
        if subtitle:
            _add_textbox(slide, Inches(0.8), Inches(4.5), Inches(6), Inches(1),
                         subtitle, ctx, on_dark=True)

    elif layout_id == "cover-left":
        _add_textbox(slide, Inches(0.8), Inches(2.0), Inches(8), Inches(2),
                     title, ctx, is_title=True)
        if subtitle:
            _add_textbox(slide, Inches(0.8), Inches(4.2), Inches(8), Inches(1),
                         subtitle, ctx)
        apply_accent_bar(slide, ctx, top=Inches(1.5), width=Inches(2))

    else:  # cover-center
        apply_accent_bar(slide, ctx, top=Inches(2.0), left=Inches(5.5), width=Inches(2.3))
        _add_textbox(slide, Inches(1.5), Inches(2.5), Inches(10.3), Inches(2),
                     title, ctx, is_title=True, alignment=PP_ALIGN.CENTER)
        if subtitle:
            _add_textbox(slide, Inches(2), Inches(4.5), Inches(9.3), Inches(1),
                         subtitle, ctx, alignment=PP_ALIGN.CENTER)


# --- Content slides ---

def _build_content(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    body = content.get("body", "")

    if layout_id == "content-left-right":
        apply_accent_bar(slide, ctx, top=0, left=0, width=Inches(0.08), height=SLIDE_H)
        _add_textbox(slide, Inches(0.5), Inches(0.5), Inches(5.5), Inches(0.8),
                     heading, ctx, is_heading=True)
        _add_bullet_textbox(slide, Inches(0.5), Inches(1.5), Inches(5.5), Inches(5), body, ctx)

    elif layout_id == "content-cards":
        _add_textbox(slide, Inches(0.5), Inches(0.3), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        lines = [l.strip() for l in body.split("\n") if l.strip()]
        cards_per_row = min(len(lines), 3)
        card_w = Inches(12.0 / cards_per_row - 0.2)
        for i, line in enumerate(lines[:6]):
            row = i // cards_per_row
            col = i % cards_per_row
            left = Inches(0.5 + col * (12.0 / cards_per_row))
            top = Inches(1.5 + row * 2.8)
            card = slide.shapes.add_shape(1, left, top, card_w, Inches(2.3))
            card.fill.solid()
            card.fill.fore_color.rgb = ctx["light_bg_rgb"]
            card.line.fill.background()
            _add_textbox(slide, left + Inches(0.2), top + Inches(0.2),
                         card_w - Inches(0.4), Inches(1.8), line, ctx)

    elif layout_id == "content-timeline":
        _add_textbox(slide, Inches(0.5), Inches(0.3), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        lines = [l.strip() for l in body.split("\n") if l.strip()]
        for i, line in enumerate(lines[:8]):
            y = Inches(1.5 + i * 0.7)
            dot = slide.shapes.add_shape(9, Inches(1.2), y + Inches(0.15),
                                         Inches(0.15), Inches(0.15))
            dot.fill.solid()
            dot.fill.fore_color.rgb = ctx["accent_rgb"]
            dot.line.fill.background()
            if i < len(lines) - 1:
                ln = slide.shapes.add_shape(1, Inches(1.26), y + Inches(0.3),
                                            Inches(0.03), Inches(0.4))
                ln.fill.solid()
                ln.fill.fore_color.rgb = ctx["secondary_rgb"]
                ln.line.fill.background()
            _add_textbox(slide, Inches(1.8), y, Inches(10), Inches(0.6), line, ctx)

    else:  # content-top-bottom
        apply_accent_bar(slide, ctx, top=0, left=0, width=Inches(0.08), height=SLIDE_H)
        _add_textbox(slide, Inches(0.5), Inches(0.5), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        _add_bullet_textbox(slide, Inches(0.5), Inches(1.5), Inches(12), Inches(5), body, ctx)


# --- Data slides ---

def _build_data(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    items_text = content.get("items", "")
    items = _parse_kv_items(items_text)

    if layout_id == "data-bar":
        _add_textbox(slide, Inches(0.5), Inches(0.3), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        numeric_items = [(l, v) for l, v in items if isinstance(v, (int, float))]
        max_val = max([v for _, v in numeric_items], default=1)
        for i, (label, value) in enumerate(items[:8]):
            y = Inches(1.5 + i * 0.7)
            _add_textbox(slide, Inches(0.5), y, Inches(2.5), Inches(0.5), label, ctx)
            if isinstance(value, (int, float)) and max_val > 0:
                bar_w = int(Inches(10) * (value / max_val))
            else:
                bar_w = Inches(2)
            bar = slide.shapes.add_shape(1, Inches(3.2), y + Inches(0.1),
                                         bar_w, Inches(0.35))
            bar.fill.solid()
            bar.fill.fore_color.rgb = ctx["accent_rgb"] if i % 2 == 0 else ctx["primary_rgb"]
            bar.line.fill.background()
            _add_textbox(slide, Inches(3.2) + bar_w + Inches(0.2), y,
                         Inches(1), Inches(0.5), str(value), ctx)

    elif layout_id == "data-table":
        _add_textbox(slide, Inches(0.5), Inches(0.3), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        rows = len(items) + 1
        table_shape = slide.shapes.add_table(rows, 2, Inches(0.5), Inches(1.5),
                                             Inches(12), Inches(0.5 * rows))
        table = table_shape.table
        table.cell(0, 0).text = "指标"
        table.cell(0, 1).text = "数据"
        for i, (label, value) in enumerate(items):
            table.cell(i + 1, 0).text = label
            table.cell(i + 1, 1).text = str(value)

    else:  # data-metrics
        _add_textbox(slide, Inches(0.5), Inches(0.3), Inches(12), Inches(0.8),
                     heading, ctx, is_heading=True)
        metrics_per_row = min(len(items), 4)
        for i, (label, value) in enumerate(items[:8]):
            row = i // metrics_per_row
            col = i % metrics_per_row
            left = Inches(0.5 + col * 3.1)
            top = Inches(1.8 + row * 2.5)
            _add_textbox(slide, left, top, Inches(2.8), Inches(1.2),
                         str(value), ctx, is_title=True, alignment=PP_ALIGN.CENTER)
            _add_textbox(slide, left, top + Inches(1.2), Inches(2.8), Inches(0.5),
                         label, ctx, alignment=PP_ALIGN.CENTER)


def _parse_kv_items(text):
    """Parse 'label: value' or 'label：value' lines into (label, value) tuples."""
    items = []
    for line in str(text).split("\n"):
        line = line.strip()
        if not line:
            continue
        if "：" in line:
            parts = line.split("：", 1)
        elif ":" in line:
            parts = line.split(":", 1)
        else:
            items.append((line, ""))
            continue
        label = parts[0].strip()
        value_str = parts[1].strip()
        try:
            value = float(value_str.replace(",", "").replace("万", "0000").replace("亿", "00000000"))
        except ValueError:
            value = value_str
        items.append((label, value))
    return items


# --- End slides ---

def _build_end(prs, heading, content, layout_id, ctx):
    slide = _add_blank_slide(prs)
    apply_slide_background(slide, ctx)
    contact = content.get("contact", "")
    author = content.get("author", "")

    if layout_id == "end-split":
        apply_accent_bar(slide, ctx, top=0, left=0, width=Inches(0.08), height=SLIDE_H)
        _add_textbox(slide, Inches(0.8), Inches(2.5), Inches(5), Inches(1.5),
                     heading, ctx, is_title=True)
        footer_text = "\n".join([t for t in [author, contact] if t])
        if footer_text:
            _add_textbox(slide, Inches(0.8), Inches(4.2), Inches(5), Inches(1.5),
                         footer_text, ctx)
    else:  # end-center
        _add_textbox(slide, Inches(2), Inches(2.5), Inches(9.3), Inches(2),
                     heading, ctx, is_title=True, alignment=PP_ALIGN.CENTER)
        footer_text = " · ".join([t for t in [author, contact] if t])
        if footer_text:
            _add_textbox(slide, Inches(2), Inches(4.5), Inches(9.3), Inches(1),
                         footer_text, ctx, alignment=PP_ALIGN.CENTER)
        apply_accent_bar(slide, ctx, top=Inches(6.5), left=Inches(5.5), width=Inches(2.3))
