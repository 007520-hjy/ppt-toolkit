"""
PPT Toolkit — Web wizard for generating .pptx presentations.
Single Flask app: serves static frontend + POST /api/generate.
"""
import json
import os
from pathlib import Path

from flask import Flask, request, send_file, jsonify

from engine.exporter import export_pptx

app = Flask(__name__, static_folder="static", static_url_path="")
BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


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
    """Receive slide JSON, return .pptx file."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求数据为空"}), 400

    scene = data.get("scene", "work-report")
    title = data.get("title", "未命名演示文稿")
    slides_data = data.get("slides", [])
    style = data.get("style", {})

    output_path = OUTPUT_DIR / f"{title}.pptx"

    try:
        export_pptx(
            scene=scene,
            title=title,
            slides=slides_data,
            style=style,
            output_path=str(output_path),
        )
        return send_file(
            str(output_path),
            as_attachment=True,
            download_name=f"{title}.pptx",
            mimetype="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    except Exception as e:
        return jsonify({"error": f"生成失败: {str(e)}"}), 500


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
