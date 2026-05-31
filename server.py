"""
PPT Toolkit — Web wizard for generating .pptx presentations.
Single Flask app: serves static frontend + POST /api/generate.
"""
import json
import os
import uuid
from pathlib import Path

from flask import Flask, request, send_file, jsonify
import urllib.request
import urllib.error

from engine.exporter import export_pptx

QWEN_KEY = "sk-63a0009b3c774a6c8beb367b0c8fffba"
QWEN_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

app = Flask(__name__, static_folder="static", static_url_path="")
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Store generated files: {download_id: (path, filename)}
_downloads = {}


@app.route("/")
def index():
    """Serve the main wizard page."""
    return send_file(BASE_DIR / "static" / "index.html")


@app.route("/templates/<filename>")
def serve_template(filename):
    """Serve template JSON config files."""
    return send_file(BASE_DIR / "templates" / filename)


@app.route("/api/generate", methods=["POST"])
def generate():
    """Receive slide JSON, save .pptx, return download ID."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求数据为空"}), 400

    scene = data.get("scene", "work-report")
    title = data.get("title", "未命名演示文稿")
    slides_data = data.get("slides", [])
    style = data.get("style", {})

    download_id = uuid.uuid4().hex[:12]
    safe_name = title.replace("/", "_").replace("\\", "_")
    output_path = OUTPUT_DIR / f"{download_id}_{safe_name}.pptx"

    try:
        export_pptx(
            scene=scene,
            title=title,
            slides=slides_data,
            style=style,
            output_path=str(output_path),
        )
        _downloads[download_id] = (str(output_path), f"{safe_name}.pptx")
        return jsonify({"download_id": download_id})
    except Exception as e:
        return jsonify({"error": f"生成失败: {str(e)}"}), 500


@app.route("/api/download/<download_id>")
def download(download_id):
    """Serve generated .pptx file for download."""
    info = _downloads.get(download_id)
    if not info:
        return jsonify({"error": "文件不存在或已过期"}), 404

    filepath, filename = info
    return send_file(
        filepath,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


@app.route("/api/ai-fill", methods=["POST"])
def ai_fill():
    """Call DeepSeek to generate content for a form field."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求数据为空"}), 400

    scene_name = data.get("scene_name", "")
    field_label = data.get("field_label", "")
    field_hint = data.get("field_hint", "")
    existing = data.get("existing", "")

    prompt = (
        "你是专业的文档写作助手。\n"
        f"用户正在制作[{scene_name}]PPT，需要填写[{field_label}]这一项。\n"
    )
    if field_hint:
        prompt += f"字段说明：{field_hint}\n"
    if existing:
        prompt += f"用户已写内容：{existing}\n请优化补充，更专业完整：\n"
    else:
        prompt += "请生成内容。\n"
    prompt += "要求：专业简洁，每条一行，2-5条要点。只输出内容，不要解释。"

    try:
        req_body = json.dumps({
            "model": "qwen-plus",
            "messages": [
                {"role": "system", "content": "你是专业的PPT文档写作助手。只输出内容本身，不解释。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 800,
        }).encode("utf-8")

        req = urllib.request.Request(QWEN_URL, data=req_body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {QWEN_KEY}",
        })

        resp = urllib.request.urlopen(req, timeout=30)
        result = json.loads(resp.read().decode("utf-8"))
        text = result["choices"][0]["message"]["content"].strip()
        return jsonify({"content": text})

    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8") if e.fp else str(e)
        return jsonify({"error": f"AI 接口错误: {err_body}"}), 500
    except Exception as e:
        return jsonify({"error": f"AI 请求失败: {str(e)}"}), 500


@app.route("/api/ai-generate-all", methods=["POST"])
def ai_generate_all():
    """Take user description, call Qwen to generate complete PPT structure."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求数据为空"}), 400

    description = data.get("description", "")
    scene = data.get("scene", "work-report")

    if not description.strip():
        return jsonify({"error": "请描述你想要的内容"}), 400

    prompt = (
        "你是PPT设计专家。用户描述了他想要的演示文稿内容，请生成完整的PPT结构。\n\n"
        f"场景类型：{scene}\n"
        f"用户描述：{description}\n\n"
        "请输出JSON格式（只输出JSON，不要任何解释）：\n"
        "{\n"
        '  "title": "演示文稿标题",\n'
        '  "slides": [\n'
        '    {"type": "cover", "layout": "cover-center", "title": "封面标题", "content": {"title": "主标题", "subtitle": "副标题"}},\n'
        '    {"type": "content", "layout": "content-top-bottom", "title": "页面标题", "content": {"body": "要点1\\n要点2\\n要点3"}},\n'
        '    {"type": "content", "layout": "content-cards", "title": "页面标题", "content": {"body": "卡片1内容\\n卡片2内容\\n卡片3内容\\n卡片4内容"}},\n'
        '    {"type": "data", "layout": "data-metrics", "title": "关键数据", "content": {"items": "指标1：数值1\\n指标2：数值2\\n指标3：数值3"}},\n'
        '    {"type": "end", "layout": "end-center", "title": "谢谢", "content": {"author": "作者", "contact": "联系方式"}}\n'
        '  ],\n'
        '  "style": {"color": "deep-blue", "font": "yahei", "shape": "rounded", "density": "moderate"}\n'
        "}\n\n"
        "要求：\n"
        "1. 根据用户描述来决定幻灯片的数量和内容，不要固定页数。内容丰富的多几页，简单描述就精简些\n"
        "2. 每条内容写完整句子，根据实际需要决定每条的长度，不要填占位符\n"
        "3. 用户提到了具体数字就生成数据页，没提到就不要硬编\n"
        "4. 必须有封面页和结束页，中间的页数根据内容量灵活决定\n"
        "5. 版式根据内容性质选择：要点多用content-cards，叙述性用content-top-bottom，有时间线的用content-timeline\n"
        "6. 配色从下面选一个最适合场景的：deep-blue(商务), cyber-purple(科技), mint-green(清新), black-gold(高端), sunset-orange(活力), aurora-teal(现代)\n"
        "7. 必须是合法JSON"
    )

    try:
        req_body = json.dumps({
            "model": "qwen-plus",
            "messages": [
                {"role": "system", "content": "你是PPT设计专家。只输出合法JSON，不要解释。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.8,
            "max_tokens": 3000,
            "response_format": {"type": "json_object"},
        }).encode("utf-8")

        req = urllib.request.Request(QWEN_URL, data=req_body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {QWEN_KEY}",
        })

        resp = urllib.request.urlopen(req, timeout=60)
        result = json.loads(resp.read().decode("utf-8"))
        ai_text = result["choices"][0]["message"]["content"].strip()

        # Parse AI-generated JSON
        ai_data = json.loads(ai_text)
        return jsonify(ai_data)

    except json.JSONDecodeError as e:
        return jsonify({"error": f"AI 返回格式异常: {str(e)}"}), 500
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8") if e.fp else str(e)
        return jsonify({"error": f"AI 接口错误: {err_body}"}), 500
    except Exception as e:
        return jsonify({"error": f"AI 请求失败: {str(e)}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
