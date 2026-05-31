/**
 * API communication with Flask backend.
 */
const API = {
  /**
   * POST slide data to backend and trigger .pptx download.
   * @param {Object} payload - {scene, title, slides, style}
   */
  async generatePPTX(payload) {
    const resp = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ error: '网络请求失败' }));
      throw new Error(err.error || `服务器错误 (${resp.status})`);
    }

    // Trigger download
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${payload.title || '演示文稿'}.pptx`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  },

  /**
   * Fetch a template JSON config from /templates/ path.
   */
  async loadTemplate(filename) {
    const resp = await fetch(`/templates/${filename}`);
    if (!resp.ok) throw new Error(`加载配置文件失败: ${filename}`);
    return resp.json();
  }
};
