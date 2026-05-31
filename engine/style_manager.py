"""
Style Manager — loads color/font/shape config and applies to PPT elements.
"""
import json
from pathlib import Path

from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

BASE_DIR = Path(__file__).parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"


def _load_json(filename):
    with open(TEMPLATES_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


def load_palette(palette_id):
    """Return a color palette dict by id."""
    data = _load_json("colors.json")
    return data["palettes"].get(palette_id, data["palettes"]["deep-blue"])


def load_font_pair(font_id):
    """Return a font pairing dict by id."""
    data = _load_json("fonts.json")
    return data["font_pairs"].get(font_id, data["font_pairs"]["yahei"])


def load_shape_style(shape_id):
    """Return shape style dict by id."""
    data = _load_json("shapes.json")
    return data["shapes"].get(shape_id, data["shapes"]["rounded"])


def load_density(density_id):
    """Return decoration density dict by id."""
    data = _load_json("shapes.json")
    return data["density"].get(density_id, data["density"]["moderate"])


def parse_color(hex_str):
    """Convert '#RRGGBB' to RGBColor."""
    hex_str = hex_str.lstrip("#")
    return RGBColor(int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16))


def build_style_context(color_id, font_id, shape_id, density_id):
    """Build a complete style context dict for use by exporter."""
    palette = load_palette(color_id)
    fonts = load_font_pair(font_id)
    shape = load_shape_style(shape_id)
    density = load_density(density_id)

    return {
        "palette": palette,
        "fonts": fonts,
        "shape": shape,
        "density": density,
        # Pre-parsed RGB colors
        "primary_rgb": parse_color(palette["primary"]),
        "secondary_rgb": parse_color(palette["secondary"]),
        "accent_rgb": parse_color(palette["accent"]),
        "bg_rgb": parse_color(palette["background"]),
        "text_rgb": parse_color(palette["text"]),
        "light_bg_rgb": parse_color(palette["light_bg"]),
        "dark_text_rgb": parse_color(palette["dark_text"]),
        # Sizes
        "title_size": Pt(36),
        "heading_size": Pt(28),
        "body_size": Pt(18),
        "small_size": Pt(14),
    }


def apply_text_style(run, style_ctx, is_title=False, is_heading=False, on_dark=False):
    """Apply font, size, and color to a text run."""
    font_pair = style_ctx["fonts"]
    font_name = font_pair["title_font"] if (is_title or is_heading) else font_pair["body_font"]
    run.font.name = font_name

    if is_title:
        run.font.size = style_ctx["title_size"]
    elif is_heading:
        run.font.size = style_ctx["heading_size"]
    else:
        run.font.size = style_ctx["body_size"]

    run.font.color.rgb = style_ctx["dark_text_rgb"] if on_dark else style_ctx["text_rgb"]
    run.font.bold = is_title or is_heading


def apply_slide_background(slide, style_ctx):
    """Set slide background color."""
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = style_ctx["bg_rgb"]


def apply_accent_bar(slide, style_ctx, left=0, top=0, width=None, height=Inches(0.08)):
    """Add a colored accent bar to a slide."""
    if width is None:
        width = Inches(10)
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE.RECTANGLE
        left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = style_ctx["accent_rgb"]
    shape.line.fill.background()
    return shape
