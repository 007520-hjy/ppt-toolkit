/**
 * API communication with Flask backend.
 */
const API = {
  /**
   * POST slide data to backend, get download ID, then trigger download.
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

    const result = await resp.json();
    if (!result.download_id) {
      throw new Error('服务器返回异常');
    }

    // Direct download via browser navigation — avoids blob issues
    window.location.href = `/api/download/${result.download_id}`;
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
