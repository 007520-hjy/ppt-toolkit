/**
 * Dynamic form builder — reads scenes.json and renders the right form.
 */
const FormBuilder = {
  sceneData: null,
  fields: [],

  async init() {
    if (!Wizard.state.scene) return;
    if (!this.sceneData) {
      this.sceneData = await API.loadTemplate('scenes.json');
    }
    const scene = this.sceneData.scenes[Wizard.state.scene];
    if (!scene) return;
    this.fields = scene.fields;
    this._renderForm(scene);
  },

  _renderForm(scene) {
    const container = document.getElementById('form-container');
    const exampleDiv = document.getElementById('example-content');
    if (!container) return;

    let html = `<h2>${scene.icon} ${scene.name}</h2>
      <p class="step-desc">${scene.description}</p>`;

    scene.fields.forEach(field => {
      const value = Wizard.state.formData[field.key] || '';
      const requiredMark = field.required ? '<span class="required-star">*</span>' : '';
      const hintIcon = field.hint
        ? `<span class="hint-icon" data-hint="${this._escapeAttr(field.hint)}" title="${this._escapeAttr(field.hint)}">?</span>`
        : '';
      const isError = field.required && !value.trim() ? ' has-error' : '';

      let inputHtml = '';
      const aiBtn = field.type !== 'keyvalue_list'
        ? `<button class="btn-ai" data-key="${field.key}" title="AI 帮我写" type="button">✨ AI帮我写</button>`
        : '';

      if (field.type === 'textarea') {
        inputHtml = `<textarea id="field-${field.key}" placeholder="${this._escapeAttr(field.placeholder || '')}" data-key="${field.key}" data-required="${field.required}">${this._escapeHtml(value)}</textarea>`;
      } else if (field.type === 'keyvalue_list') {
        inputHtml = this._renderKVList(field, value);
      } else {
        inputHtml = `<input type="text" id="field-${field.key}" placeholder="${this._escapeAttr(field.placeholder || '')}" value="${this._escapeHtml(value)}" data-key="${field.key}" data-required="${field.required}">`;
      }

      html += `<div class="form-group${isError}" id="fg-${field.key}">
        <label>${requiredMark} ${field.label} ${hintIcon}</label>
        <div class="input-row">${inputHtml}${aiBtn}</div>
        ${field.hint ? `<div class="field-hint">${field.hint}</div>` : ''}
        <div class="error-msg">请填写此项</div>
      </div>`;
    });

    container.innerHTML = html;

    // Example
    if (scene.example && exampleDiv) {
      let exText = '';
      for (const [k, v] of Object.entries(scene.example)) {
        const lbl = this._fieldLabel(k);
        exText += `${lbl}：${v}\n\n`;
      }
      exampleDiv.innerHTML = `<h4>📋 填写示例（仅供参考）</h4><pre>${this._escapeHtml(exText.trim())}</pre>`;
    }

    this._bindEvents();
  },

  _renderKVList(field, value) {
    const pairs = value ? value.split('\n').filter(l => l.trim()) : [''];
    const rows = pairs.map((pair, i) => `
      <div class="kv-row">
        <input type="text" class="kv-input" data-key="${field.key}" data-index="${i}" placeholder="${this._escapeAttr(field.placeholder || '指标：数值')}" value="${this._escapeHtml(pair)}">
        ${pairs.length > 1 ? `<button class="btn-icon kv-remove" data-key="${field.key}" data-index="${i}">×</button>` : ''}
      </div>`).join('');

    return `<div class="kv-container" data-key="${field.key}">
      ${rows}
      <button class="btn-ghost kv-add" data-key="${field.key}" style="margin-top:8px">+ 添加一项</button>
    </div>`;
  },

  _bindEvents() {
    // Text inputs & textareas
    document.querySelectorAll('#form-container input[type="text"], #form-container textarea').forEach(el => {
      if (el.classList.contains('kv-input')) return;
      el.addEventListener('input', () => {
        Wizard.state.formData[el.dataset.key] = el.value;
        Wizard._saveToStorage();
        // Clear error state on input
        const fg = document.getElementById(`fg-${el.dataset.key}`);
        if (fg && el.value.trim()) fg.classList.remove('has-error');
      });
    });

    // Hint icon hover
    document.querySelectorAll('.hint-icon').forEach(icon => {
      let popup = null;
      icon.addEventListener('mouseenter', () => {
        popup = document.createElement('div');
        popup.className = 'hint-popup show';
        popup.textContent = icon.dataset.hint;
        document.body.appendChild(popup);
        const rect = icon.getBoundingClientRect();
        popup.style.left = Math.min(rect.left, window.innerWidth - 300) + 'px';
        popup.style.top = (rect.bottom + 8) + 'px';
      });
      icon.addEventListener('mouseleave', () => {
        if (popup) { popup.remove(); popup = null; }
      });
    });

    // KV add button
    document.querySelectorAll('.kv-add').forEach(btn => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.key;
        const container = document.querySelector(`.kv-container[data-key="${key}"]`);
        const idx = container.querySelectorAll('.kv-row').length;
        const row = document.createElement('div');
        row.className = 'kv-row';
        row.innerHTML = `<input type="text" class="kv-input" data-key="${key}" data-index="${idx}" placeholder="指标：数值">
          <button class="btn-icon kv-remove" data-key="${key}" data-index="${idx}">×</button>`;
        container.insertBefore(row, btn);
        row.querySelector('.kv-remove').addEventListener('click', function() {
          row.remove();
          FormBuilder._saveKVData(key);
        });
        row.querySelector('.kv-input').addEventListener('input', () => FormBuilder._saveKVData(key));
      });
    });

    // KV remove button
    document.querySelectorAll('.kv-remove').forEach(btn => {
      btn.addEventListener('click', function() {
        this.closest('.kv-row').remove();
        FormBuilder._saveKVData(this.dataset.key);
      });
    });

    // KV inputs
    document.querySelectorAll('.kv-input').forEach(input => {
      input.addEventListener('input', () => {
        FormBuilder._saveKVData(input.dataset.key);
      });
    });

    // Toggle example
    const toggleBtn = document.getElementById('toggle-example');
    if (toggleBtn) {
      toggleBtn.addEventListener('click', () => {
        document.getElementById('example-content').classList.toggle('show');
      });
    }

    // AI buttons
    this._bindAI();
  },

  _bindAI() {
    const aiBtns = document.querySelectorAll('.btn-ai');
    if (aiBtns.length === 0) return;

    aiBtns.forEach(btn => {
      btn.addEventListener('click', async () => {
        const key = btn.dataset.key;
        const field = this.fields.find(f => f.key === key);
        if (!field) return;

        btn.disabled = true;
        btn.textContent = '⏳ 生成中...';

        const existing = Wizard.state.formData[key] || '';
        const sceneName = this.sceneData?.scenes?.[Wizard.state.scene]?.name || '';

        try {
          const result = await AIHelper.generate(
            sceneName,
            field.label,
            field.hint || '',
            existing
          );

          btn.disabled = false;
          btn.textContent = '✨ AI帮我写';

          if (result) {
            const el = document.getElementById(`field-${key}`);
            if (el) {
              el.value = result;
              Wizard.state.formData[key] = result;
              Wizard._saveToStorage();
              const fg = document.getElementById(`fg-${key}`);
              if (fg) fg.classList.remove('has-error');
            }
          }
        } catch (err) {
          btn.disabled = false;
          btn.textContent = '✨ AI帮我写';
          alert('AI 生成失败: ' + (err.message || '请稍后重试'));
        }
      });
    });
  },

  _saveKVData(key) {
    const values = [];
    document.querySelectorAll(`.kv-input[data-key="${key}"]`).forEach(el => {
      if (el.value.trim()) values.push(el.value.trim());
    });
    Wizard.state.formData[key] = values.join('\n');
    Wizard._saveToStorage();
  },

  getMissingRequired() {
    return this.fields
      .filter(f => f.required && !(Wizard.state.formData[f.key] || '').trim())
      .map(f => f.label);
  },

  _fieldLabel(key) {
    const f = this.fields.find(ff => ff.key === key);
    return f ? f.label : key;
  },

  _escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  },

  _escapeAttr(str) {
    return str.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  },
};
