"""
Layout Engine — analyzes content and selects the best layout variant.
"""
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent


def _load_layouts():
    with open(BASE_DIR / "templates" / "layouts.json", "r", encoding="utf-8") as f:
        return json.load(f)


def select_best_layout(slide_type, content_data):
    """
    Given a slide type ('cover', 'content', 'data', 'end') and the user's
    content data, return the best layout variant id.
    """
    layouts = _load_layouts()
    variants = layouts["slide_types"].get(slide_type, {}).get("variants", [])
    defaults = layouts["default_layouts"]

    if not variants:
        return defaults.get(slide_type, f"{slide_type}-center")

    if slide_type == "cover":
        if content_data.get("subtitle"):
            return "cover-left"
        if content_data.get("image"):
            return "cover-full"
        return "cover-center"

    elif slide_type == "content":
        body = content_data.get("body", "") or content_data.get("points", "")
        points_count = _count_bullets(body)
        if content_data.get("image"):
            return "content-left-right"
        if points_count >= 4:
            return "content-cards"
        if _has_timeline_markers(body):
            return "content-timeline"
        return "content-top-bottom"

    elif slide_type == "data":
        items = content_data.get("items", []) or content_data.get("metrics", [])
        count = len(items) if isinstance(items, list) else _count_lines(items)
        if count > 5:
            return "data-table"
        if count >= 3:
            return "data-bar"
        return "data-metrics"

    elif slide_type == "end":
        if content_data.get("contact") or content_data.get("qr_code"):
            return "end-split"
        return "end-center"

    return defaults.get(slide_type, f"{slide_type}-center")


def _count_bullets(text):
    """Count bullet points in text."""
    if not text:
        return 0
    lines = [l.strip() for l in str(text).split("\n") if l.strip()]
    return len(lines)


def _count_lines(text):
    """Count non-empty lines."""
    if not text:
        return 0
    return len([l for l in str(text).split("\n") if l.strip()])


def _has_timeline_markers(text):
    """Check if text contains time-related markers."""
    if not text:
        return False
    text = str(text)
    return bool(re.search(r'(Q[1-4]|季度|月|年|阶段|第[一二三四五六七八九十\d]+[步阶段])', text))
