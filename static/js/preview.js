/**
 * Preview editor — slide thumbnails, CSS preview, drag-sort, style bar.
 */
const Preview = {
  init() {
    // Ensure slides exist
    if (!Wizard.state.slides || Wizard.state.slides.length === 0) {
      Wizard.state.slides = Wizard._buildSlidesFromForm();
      Wizard._saveToStorage();
    }
    this._render();
  },

  _render() {
    const slides = Wizard.state.slides;
    const container = document.getElementById('preview-container');
    if (!container) return;

    const typeIcons = { cover: '📄', content: '📝', data: '📊', end: '🙏' };

    const thumbHtml = slides.map((s, i) => {
      const icon = typeIcons[s.type] || '📄';
      const canDelete = s.type !== 'cover' && s.type !== 'end';
      return `<div class="thumbnail-item${i === 0 ? ' active' : ''}" data-index="${i}" draggable="true">
        <span class="thumb-type">${icon}</span>
        <span class="thumb-title">${s.title || '无标题'}</span>
        ${canDelete ? `<span class="thumb-actions"><button class="thumb-delete" data-index="${i}">🗑</button></span>` : ''}
      </div>`;
    }).join('');

    container.innerHTML = `
      <h2>👁️ 预览调整</h2>
      <p class="step-desc">查看效果，拖拽排序，切换版式，一键换肤</p>

      <div class="preview-layout">
        <div class="thumbnail-list" id="thumbnail-list">
          ${thumbHtml}
          <button class="btn-ghost" id="btn-add-slide" style="margin-top:8px;width:100%;text-align:center;border:1px dashed #CBD5E1;border-radius:8px;padding:10px;">+ 添加页面</button>
        </div>

        <div class="preview-area">
          <div class="slide-preview" id="slide-preview"></div>
          <div class="style-bar" id="style-bar"></div>
        </div>
      </div>
    `;

    this._renderPreview(0);
    this._bindThumbnails();
    this._bindDragDrop();
    this._bindAddSlide();
  },

  _renderPreview(index) {
    const preview = document.getElementById('slide-preview');
    if (!preview) return;
    const slides = Wizard.state.slides;
    if (!slides[index]) return;

    const s = slides[index];
    const content = s.content || {};

    let html = '';
    if (s.type === 'cover') {
      html = PreviewTemplates.cover(content, s.layout);
    } else if (s.type === 'content') {
      html = PreviewTemplates.content(content, s.layout);
    } else if (s.type === 'data') {
      html = PreviewTemplates.data(content, s.layout);
    } else if (s.type === 'end') {
      html = PreviewTemplates.end(content, s.layout);
    } else {
      html = `<div style="padding:40px"><h3>${s.title}</h3><p>${content.body || ''}</p></div>`;
    }

    preview.innerHTML = html;
    this._renderLayoutSwitcher(s);
  },

  _renderLayoutSwitcher(slide) {
    const bar = document.getElementById('style-bar');
    if (!bar) return;

    const layoutNames = {
      cover: { 'cover-center': '居中', 'cover-left': '左对齐', 'cover-full': '全幅' },
      content: { 'content-top-bottom': '上下', 'content-left-right': '分栏', 'content-cards': '卡片', 'content-timeline': '时间轴' },
      data: { 'data-metrics': '指标', 'data-bar': '柱状', 'data-table': '表格' },
      end: { 'end-center': '居中', 'end-split': '分栏' },
    };
    const variants = layoutNames[slide.type] || {};

    const layoutBtns = Object.entries(variants).map(([id, name]) => {
      const sel = slide.layout === id ? ' selected' : '';
      return `<span class="shape-option${sel}" data-layout="${id}">${name}版式</span>`;
    }).join('');

    const quickColors = ['deep-blue','graphite','cyber-purple','aurora-teal','sunset-orange','mint-green','black-gold','midnight-blue'];
    const colorSwatches = quickColors.map(c => {
      return `<div class="color-swatch quick-swatch" data-color="${c}" title="快速切换配色" style="background:var(--primary)"></div>`;
    }).join('');

    bar.innerHTML = `
      <div class="style-group">
        <span class="style-group-label">版式切换：</span>${layoutBtns}
      </div>
      <div class="style-group">
        <span class="style-group-label">一键换肤：</span>${colorSwatches}
      </div>
    `;

    // Bind layout buttons
    bar.querySelectorAll('[data-layout]').forEach(btn => {
      btn.addEventListener('click', () => {
        slide.layout = btn.dataset.layout;
        Wizard._saveToStorage();
        this._renderPreview(this._currentIndex());
      });
    });

    // Bind quick color swatches
    bar.querySelectorAll('.quick-swatch').forEach(sw => {
      sw.addEventListener('click', () => {
        Wizard.state.style.color = sw.dataset.color;
        Wizard._saveToStorage();
        document.documentElement.setAttribute('data-theme', sw.dataset.color);
        this._renderPreview(this._currentIndex());
      });
    });
  },

  _currentIndex() {
    const active = document.querySelector('.thumbnail-item.active');
    return active ? parseInt(active.dataset.index) : 0;
  },

  _bindThumbnails() {
    document.querySelectorAll('.thumbnail-item').forEach(item => {
      item.addEventListener('click', () => {
        document.querySelectorAll('.thumbnail-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        this._renderPreview(parseInt(item.dataset.index));
      });
    });

    document.querySelectorAll('.thumb-delete').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const idx = parseInt(btn.dataset.index);
        Wizard.state.slides.splice(idx, 1);
        Wizard._saveToStorage();
        this._render();
        const newIdx = Math.min(idx, Wizard.state.slides.length - 1);
        this._renderPreview(newIdx);
        // Highlight the new active thumbnail
        const items = document.querySelectorAll('.thumbnail-item');
        items.forEach(i => i.classList.remove('active'));
        if (items[newIdx]) items[newIdx].classList.add('active');
      });
    });
  },

  _bindDragDrop() {
    const list = document.getElementById('thumbnail-list');
    if (!list) return;
    let dragIdx = -1;

    list.addEventListener('dragstart', (e) => {
      const item = e.target.closest('.thumbnail-item');
      if (!item) return;
      dragIdx = parseInt(item.dataset.index);
      item.classList.add('dragging');
      e.dataTransfer.effectAllowed = 'move';
    });

    list.addEventListener('dragover', (e) => {
      e.preventDefault();
      e.dataTransfer.dropEffect = 'move';
    });

    list.addEventListener('drop', (e) => {
      e.preventDefault();
      const item = e.target.closest('.thumbnail-item');
      if (!item || dragIdx < 0) return;
      const overIdx = parseInt(item.dataset.index);
      if (overIdx !== dragIdx) {
        const slides = Wizard.state.slides;
        const [moved] = slides.splice(dragIdx, 1);
        slides.splice(overIdx, 0, moved);
        Wizard._saveToStorage();
        this._render();
        this._renderPreview(overIdx);
      }
      dragIdx = -1;
    });

    list.addEventListener('dragend', () => {
      document.querySelectorAll('.thumbnail-item').forEach(i => i.classList.remove('dragging'));
      dragIdx = -1;
    });
  },

  _bindAddSlide() {
    const btn = document.getElementById('btn-add-slide');
    if (!btn) return;
    btn.addEventListener('click', () => {
      const newSlide = {
        type: 'content',
        layout: 'content-top-bottom',
        title: '新页面',
        content: { body: '在此编辑内容' },
      };
      const endIdx = Wizard.state.slides.length - 1;
      Wizard.state.slides.splice(endIdx, 0, newSlide);
      Wizard._saveToStorage();
      this._render();
      this._renderPreview(endIdx);
      // Highlight the new slide
      const items = document.querySelectorAll('.thumbnail-item');
      items.forEach(i => i.classList.remove('active'));
      if (items[endIdx]) items[endIdx].classList.add('active');
    });
  },
};

/**
 * Preview templates — CSS-only slide mockups
 */
const PreviewTemplates = {
  cover(content, layout) {
    const title = this._esc(content.title || '');
    const subtitle = this._esc(content.subtitle || '');
    if (layout === 'cover-full') {
      return `<div style="display:flex;height:100%"><div style="width:60%;background:var(--primary);display:flex;flex-direction:column;justify-content:center;padding:60px;color:var(--dark-text)"><div style="font-family:var(--font-title);font-size:36px;margin-bottom:12px">${title}</div>${subtitle ? `<div style="font-size:18px;opacity:0.85">${subtitle}</div>` : ''}</div><div style="flex:1"></div></div>`;
    }
    if (layout === 'cover-left') {
      return `<div style="padding:40px 60px;height:100%;display:flex;flex-direction:column;justify-content:center"><div style="width:80px;height:4px;background:var(--accent);margin-bottom:24px;border-radius:2px"></div><div style="font-family:var(--font-title);font-size:36px;color:var(--text);margin-bottom:12px">${title}</div>${subtitle ? `<div style="font-size:18px;color:#64748B">${subtitle}</div>` : ''}</div>`;
    }
    return `<div class="preview-cover-center"><div class="cover-accent"></div><div class="cover-title">${title}</div>${subtitle ? `<div class="cover-subtitle">${subtitle}</div>` : ''}</div>`;
  },

  content(content, layout) {
    const body = content.body || '';
    const lines = body.split('\n').filter(l => l.trim());
    if (layout === 'content-cards') {
      const cards = lines.slice(0, 6).map(l => `<div class="preview-card">${this._esc(l)}</div>`).join('');
      return `<div style="padding:20px 30px"><div class="preview-cards" style="padding:10px 0">${cards}</div></div>`;
    }
    if (layout === 'content-timeline') {
      const items = lines.slice(0, 8).map((l, i) => `<div style="display:flex;align-items:center;gap:16px;margin-bottom:14px"><div style="width:12px;height:12px;border-radius:50%;background:var(--accent);flex-shrink:0"></div><span style="font-size:15px">${this._esc(l)}</span></div>`).join('');
      return `<div style="padding:30px 60px">${items}</div>`;
    }
    if (layout === 'content-left-right') {
      return `<div style="display:flex;height:100%"><div style="width:50%;padding:40px"><ul class="content-bullets">${lines.map(l => `<li>${this._esc(l)}</li>`).join('')}</ul></div><div style="flex:1;background:var(--light-bg);border-radius:var(--corner-radius);margin:30px"></div></div>`;
    }
    return `<div class="preview-content-top-bottom"><div class="content-accent"></div><h3 style="font-family:var(--font-title)">内容详情</h3><ul class="content-bullets">${lines.map(l => `<li>${this._esc(l)}</li>`).join('')}</ul></div>`;
  },

  data(content, layout) {
    const items = content.items || '';
    const kvs = items.split('\n').filter(l => l.trim()).map(line => {
      const sep = line.includes('：') ? '：' : ':';
      const idx = line.indexOf(sep);
      if (idx === -1) return { label: line.trim(), value: '' };
      return { label: line.substring(0, idx).trim(), value: line.substring(idx + 1).trim() };
    });
    if (layout === 'data-bar') {
      const maxVal = Math.max(...kvs.map(kv => parseFloat(kv.value) || 0), 1);
      const bars = kvs.slice(0, 6).map((kv, i) => {
        const pct = Math.min(100, Math.max(5, ((parseFloat(kv.value) || 0) / maxVal) * 100));
        return `<div style="display:flex;align-items:center;gap:12px;margin-bottom:10px"><span style="width:100px;font-size:14px;text-align:right">${this._esc(kv.label)}</span><div style="flex:1;height:24px;background:var(--light-bg);border-radius:4px;overflow:hidden"><div style="width:${pct}%;height:100%;background:${i%2===0?'var(--accent)':'var(--primary)'};border-radius:4px"></div></div><span style="font-size:14px;width:60px">${this._esc(kv.value)}</span></div>`;
      }).join('');
      return `<div style="padding:30px 60px">${bars}</div>`;
    }
    const metrics = kvs.slice(0, 8).map(kv => `<div class="preview-metric-item"><div class="preview-metric-value">${this._esc(kv.value)}</div><div class="preview-metric-label">${this._esc(kv.label)}</div></div>`).join('');
    return `<div class="preview-metrics">${metrics}</div>`;
  },

  end(content, layout) {
    const contact = content.contact || '';
    const author = content.author || '';
    const footer = [author, contact].filter(Boolean).join(' · ');
    if (layout === 'end-split') {
      return `<div style="display:flex;height:100%"><div style="flex:1;padding:60px;display:flex;flex-direction:column;justify-content:center"><div style="font-family:var(--font-title);font-size:48px;margin-bottom:12px">谢谢</div>${footer ? `<div style="font-size:18px;color:#64748B">${this._esc(footer)}</div>` : ''}</div><div style="width:40%;background:var(--light-bg)"></div></div>`;
    }
    return `<div class="preview-end-center"><h2>谢谢</h2>${footer ? `<p style="color:#64748B;font-size:16px">${this._esc(footer)}</p>` : ''}</div>`;
  },

  _esc(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  },
};
