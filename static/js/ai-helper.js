/**
 * AI Helper — calls backend DeepSeek API for content generation.
 * No hardware requirements, all browsers supported.
 */
const AIHelper = {
  available: true,  // Always available since backend handles it

  async check() {
    return true;
  },

  /** Generate content for a form field via backend */
  async generate(sceneName, fieldLabel, fieldHint, existingContent) {
    const resp = await fetch('/api/ai-fill', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        scene_name: sceneName,
        field_label: fieldLabel,
        field_hint: fieldHint || '',
        existing: existingContent || '',
      }),
    });

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ error: '请求失败' }));
      throw new Error(err.error || 'AI 服务异常');
    }

    const data = await resp.json();
    return data.content || null;
  },

  getSetupInstructions() {
    return { title: '', steps: [] };
  },
};
