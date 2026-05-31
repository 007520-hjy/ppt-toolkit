"""
Slide Builder — takes scene config + user data and produces a structured
list of slide objects that the exporter can render.
"""
import json
from pathlib import Path

from engine.layout_engine import select_best_layout

BASE_DIR = Path(__file__).parent.parent


def _load_scenes():
    with open(BASE_DIR / "templates" / "scenes.json", "r", encoding="utf-8") as f:
        return json.load(f)


def build_slides(scene_id, form_data, style_overrides=None):
    """
    Convert form data into a list of slide dicts.
    """
    scenes = _load_scenes()
    scene = scenes["scenes"].get(scene_id, scenes["scenes"]["work-report"])
    slides = []
    overrides = style_overrides or {}

    # --- Cover slide ---
    title_key = _find_title_key(scene)
    title = form_data.get(title_key, "未命名")
    subtitle_keys = ["subtitle", "slogan", "period", "theme", "summary"]
    subtitle = ""
    for sk in subtitle_keys:
        if sk in form_data and form_data[sk]:
            subtitle = form_data[sk]
            break

    cover_data = {"title": title}
    if subtitle:
        cover_data["subtitle"] = subtitle

    slides.append({
        "type": "cover",
        "layout": overrides.get("cover", select_best_layout("cover", cover_data)),
        "title": title,
        "content": cover_data,
    })

    # --- Content slides ---
    content_field_map = {
        "work-report": [
            ("achievements", "核心成果"),
            ("problems", "问题与反思"),
            ("next_plan", "下阶段计划"),
        ],
        "product-launch": [
            ("selling_points", "核心卖点"),
            ("target_users", "目标用户"),
            ("competitors", "竞品对比"),
            ("pricing", "定价信息"),
        ],
        "business-plan": [
            ("overview", "项目概述"),
            ("problem", "市场痛点"),
            ("solution", "解决方案"),
            ("business_model", "商业模式"),
            ("team", "团队介绍"),
        ],
        "teaching": [
            ("chapters", "章节要点"),
            ("key_points", "知识点详解"),
            ("examples", "举例说明"),
        ],
        "event-planning": [
            ("schedule", "流程安排"),
            ("budget", "预算明细"),
            ("expected_effect", "预期效果"),
        ],
        "resume": [
            ("summary", "个人简介"),
            ("experience", "工作经历"),
            ("education", "教育经历"),
            ("projects", "项目经验"),
        ],
    }

    field_map = content_field_map.get(scene_id, [])
    for field_key, heading in field_map:
        value = form_data.get(field_key, "")
        if value and str(value).strip():
            slides.append({
                "type": "content",
                "layout": overrides.get(field_key, select_best_layout("content", {"body": value})),
                "title": heading,
                "content": {"body": str(value)},
            })

    # --- Data/metrics slide ---
    data_keys = ["metrics", "competitors", "budget", "skills", "market_size", "funding"]
    for dk in data_keys:
        if dk in form_data and form_data[dk] and str(form_data[dk]).strip():
            raw = str(form_data[dk])
            slides.append({
                "type": "data",
                "layout": overrides.get(dk, select_best_layout("data", {"items": raw})),
                "title": "关键数据" if dk in ("metrics", "market_size", "funding") else _data_title(dk),
                "content": {"items": raw},
            })
            break

    # --- End slide ---
    end_content = {}
    if form_data.get("contact"):
        end_content["contact"] = form_data["contact"]
    if form_data.get("name"):
        end_content["author"] = form_data["name"]

    slides.append({
        "type": "end",
        "layout": overrides.get("end", select_best_layout("end", end_content)),
        "title": "谢谢",
        "content": end_content,
    })

    return slides


def _find_title_key(scene):
    """Find the most likely title field for a scene."""
    title_candidates = ["project_name", "product_name", "course_title", "event_name", "name"]
    for f in scene["fields"]:
        if f["key"] in title_candidates:
            return f["key"]
    for f in scene["fields"]:
        if f.get("required") and f["type"] == "text":
            return f["key"]
    return scene["fields"][0]["key"] if scene["fields"] else "title"


def _data_title(key):
    titles = {
        "competitors": "竞品分析",
        "budget": "预算明细",
        "skills": "技能标签",
        "market_size": "市场规模",
        "funding": "融资需求",
    }
    return titles.get(key, "关键数据")
