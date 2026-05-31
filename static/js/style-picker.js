/**
 * Style picker — color palettes, fonts, shapes, density.
 */
const StylePicker = {
  colors: null,
  fonts: null,
  shapes: null,

  async init() {
    if (!this.colors) {
      const [c, f, s] = await Promise.all([
        API.loadTemplate('colors.json'),
        API.loadTemplate('fonts.json'),
        API.loadTemplate('shapes.json'),
      ]);
      this.colors = c.palettes;
      this.fonts = f.font_pairs;
      this.shapes = s;
    }
    this._render();
  },

  _render() {
    const container = document.getElementById('style-container');
    if (!container) return;

    // Color swatches
    const colorHtml = Object.entries(this.colors).map(([id, p]) => {
      const sel = Wizard.state.style.color === id ? ' selected' : '';
      return `<div class="color-swatch${sel}" style="background:${p.primary}" data-color="${id}" title="${p.name}（${p.category}）"></div>`;
    }).join('');

    // Font options
    const fontHtml = Object.entries(this.fonts).map(([id, f]) => {
      const sel = Wizard.state.style.font === id ? ' selected' : '';
      return `<span class="font-option${sel}" data-font="${id}" title="${f.category}">${f.name}</span>`;
    }).join('');

    // Shape options
    const shapeHtml = Object.entries(this.shapes.shapes).map(([id, s]) => {
      const sel = Wizard.state.style.shape === id ? ' selected' : '';
      return `<span class="shape-option${sel}" data-shape="${id}">${s.name}</span>`;
    }).join('');

    // Density options
    const densityHtml = Object.entries(this.shapes.density).map(([id, d]) => {
      const sel = Wizard.state.style.density === id ? ' selected' : '';
      return `<span class="density-option${sel}" data-density="${id}">${d.name}</span>`;
    }).join('');

    container.innerHTML = `
      <h2>🎨 选择风格</h2>
      <p class="step-desc">四种维度自由组合，下方预览区实时生效</p>

      <div class="style-section">
        <h3>配色方案 <span style="font-weight:400;font-size:13px;color:#94A3B8">(${Object.keys(this.colors).length}套)</span></h3>
        <div class="style-grid">${colorHtml}</div>
      </div>

      <div class="style-section">
        <h3>字体搭配 <span style="font-weight:400;font-size:13px;color:#94A3B8">(${Object.keys(this.fonts).length}组)</span></h3>
        <div class="style-grid">${fontHtml}</div>
      </div>

      <div class="style-section">
        <h3>形状风格</h3>
        <div class="style-grid">${shapeHtml}</div>
      </div>

      <div class="style-section">
        <h3>装饰密度</h3>
        <div class="style-grid">${densityHtml}</div>
      </div>

      <div class="live-preview-card">
        <h4>风格预览</h4>
        <div class="mini-slide" id="mini-slide">
          <div class="mini-accent"></div>
          <div class="mini-title">标题文字示例</div>
          <div class="mini-body">正文段落效果预览，查看字体和配色在实际幻灯片中的表现效果。</div>
        </div>
      </div>
    `;

    this._bindPickers();
    this._updateMiniPreview();
  },

  _bindPickers() {
    // Color swatches
    document.querySelectorAll('.color-swatch').forEach(el => {
      el.addEventListener('click', () => {
        document.querySelectorAll('.color-swatch').forEach(e => e.classList.remove('selected'));
        el.classList.add('selected');
        Wizard.state.style.color = el.dataset.color;
        Wizard._saveToStorage();
        this._applyTheme();
      });
    });
    // Font options
    document.querySelectorAll('.font-option').forEach(el => {
      el.addEventListener('click', () => {
        document.querySelectorAll('.font-option').forEach(e => e.classList.remove('selected'));
        el.classList.add('selected');
        Wizard.state.style.font = el.dataset.font;
        Wizard._saveToStorage();
        this._applyTheme();
      });
    });
    // Shape options
    document.querySelectorAll('.shape-option').forEach(el => {
      el.addEventListener('click', () => {
        document.querySelectorAll('.shape-option').forEach(e => e.classList.remove('selected'));
        el.classList.add('selected');
        Wizard.state.style.shape = el.dataset.shape;
        Wizard._saveToStorage();
        this._applyTheme();
      });
    });
    // Density options
    document.querySelectorAll('.density-option').forEach(el => {
      el.addEventListener('click', () => {
        document.querySelectorAll('.density-option').forEach(e => e.classList.remove('selected'));
        el.classList.add('selected');
        Wizard.state.style.density = el.dataset.density;
        Wizard._saveToStorage();
        this._applyTheme();
      });
    });
  },

  _applyTheme() {
    const s = Wizard.state.style;
    document.documentElement.setAttribute('data-theme', s.color);
    document.documentElement.setAttribute('data-font', s.font);
    document.documentElement.setAttribute('data-shape', s.shape);
    this._updateMiniPreview();
  },

  _updateMiniPreview() {
    const mini = document.getElementById('mini-slide');
    if (!mini) return;
    const cs = getComputedStyle(document.documentElement);
    mini.style.background = cs.getPropertyValue('--bg').trim();
    mini.style.borderRadius = cs.getPropertyValue('--corner-radius').trim();
    const accent = mini.querySelector('.mini-accent');
    if (accent) accent.style.background = cs.getPropertyValue('--accent').trim();
    const title = mini.querySelector('.mini-title');
    if (title) title.style.fontFamily = cs.getPropertyValue('--font-title').trim();
    const body = mini.querySelector('.mini-body');
    if (body) body.style.fontFamily = cs.getPropertyValue('--font-body').trim();
  },
};
