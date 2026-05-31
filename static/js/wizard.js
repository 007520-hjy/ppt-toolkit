/**
 * Wizard state machine — manages 5 steps, progress bar, navigation.
 */
const Wizard = {
  currentStep: 1,
  totalSteps: 5,
  state: {
    scene: null,
    formData: {},
    style: {
      color: 'deep-blue',
      font: 'yahei',
      shape: 'rounded',
      density: 'moderate',
    },
    slides: [],
  },

  init() {
    this._loadFromStorage();
    this._renderProgress();
    this.goTo(this.currentStep);
    this._bindNavButtons();
    this._applyCurrentTheme();
  },

  _loadFromStorage() {
    try {
      const saved = localStorage.getItem('ppt-toolkit-state');
      if (saved) {
        const parsed = JSON.parse(saved);
        Object.assign(this.state, parsed);
      }
    } catch (e) { /* ignore */ }
  },

  _saveToStorage() {
    try {
      localStorage.setItem('ppt-toolkit-state', JSON.stringify(this.state));
    } catch (e) { /* ignore */ }
  },

  goTo(step) {
    this.currentStep = Math.max(1, Math.min(this.totalSteps, step));
    document.querySelectorAll('.step-panel').forEach(p => p.classList.remove('active'));
    const panel = document.getElementById(`step-${this.currentStep}`);
    if (panel) panel.classList.add('active');
    this._renderProgress();
    this._updateButtons();
    window.scrollTo({ top: 0, behavior: 'smooth' });

    // Trigger step-specific init
    const hooks = {
      1: () => { if (typeof ScenePicker !== 'undefined') ScenePicker.init(); },
      2: () => { if (typeof FormBuilder !== 'undefined') FormBuilder.init(); },
      3: () => { if (typeof StylePicker !== 'undefined') StylePicker.init(); },
      4: () => { if (typeof Preview !== 'undefined') Preview.init(); },
    };
    if (hooks[step]) hooks[step]();
  },

  _renderProgress() {
    const container = document.getElementById('progress-bar');
    if (!container) return;
    const labels = ['选场景', '填内容', '选风格', '预览调整', '导出'];
    container.innerHTML = labels.map((label, i) => {
      const num = i + 1;
      let cls = '';
      if (num === this.currentStep) cls = 'active';
      else if (num < this.currentStep) cls = 'done';
      const arrow = i < labels.length - 1 ? '<span class="step-arrow">→</span>' : '';
      return `<div class="step-indicator ${cls}" data-step="${num}">
        <span class="step-num">${cls === 'done' ? '✓' : num}</span>
        <span>${label}</span>
      </div>${arrow}`;
    }).join('');

    container.querySelectorAll('.step-indicator').forEach(el => {
      el.addEventListener('click', () => {
        const s = parseInt(el.dataset.step);
        if (s <= this._maxAccessibleStep()) this.goTo(s);
      });
    });
  },

  _maxAccessibleStep() {
    if (this.state.scene) {
      if (this.state.slides.length > 0) return 4;
      if (Object.keys(this.state.formData).length > 0) return 3;
      return 2;
    }
    return 1;
  },

  _updateButtons() {
    const btnNext = document.getElementById('btn-next');
    const btnPrev = document.getElementById('btn-prev');
    if (btnPrev) btnPrev.style.visibility = this.currentStep === 1 ? 'hidden' : 'visible';
    if (btnNext) {
      btnNext.textContent = this.currentStep === 5 ? '导出PPT ⬇️' : '下一步 →';
      btnNext.disabled = false;
    }
  },

  _bindNavButtons() {
    document.getElementById('btn-prev').addEventListener('click', () => {
      this.goTo(this.currentStep - 1);
    });
    document.getElementById('btn-next').addEventListener('click', () => {
      if (this.currentStep === 5) {
        this._doExport();
        return;
      }
      if (this._validateStep()) {
        this.goTo(this.currentStep + 1);
      }
    });
  },

  _validateStep() {
    if (this.currentStep === 1) {
      if (!this.state.scene) {
        alert('请先选择一个场景');
        return false;
      }
    }
    if (this.currentStep === 2) {
      if (typeof FormBuilder !== 'undefined') {
        const missing = FormBuilder.getMissingRequired();
        if (missing.length > 0) {
          alert(`请填写必填字段：${missing.join('、')}`);
          return false;
        }
      }
      this.state.slides = this._buildSlidesFromForm();
      this._saveToStorage();
    }
    return true;
  },

  _buildSlidesFromForm() {
    const fd = this.state.formData;
    const scene = this.state.scene;
    const slides = [];

    const titleKey = this._findTitleKey();
    const title = fd[titleKey] || '未命名';
    const subtitle = fd.slogan || fd.period || fd.theme || fd.summary || '';
    slides.push({
      type: 'cover', layout: 'cover-center', title,
      content: { title, subtitle },
    });

    const fieldMaps = {
      'work-report': [['achievements','核心成果'],['problems','问题与反思'],['next_plan','下阶段计划']],
      'product-launch': [['selling_points','核心卖点'],['target_users','目标用户'],['competitors','竞品对比'],['pricing','定价信息']],
      'business-plan': [['overview','项目概述'],['problem','市场痛点'],['solution','解决方案'],['business_model','商业模式'],['team','团队介绍']],
      'teaching': [['chapters','章节要点'],['key_points','知识点详解'],['examples','举例说明']],
      'event-planning': [['schedule','流程安排'],['budget','预算明细'],['expected_effect','预期效果']],
      'resume': [['summary','个人简介'],['experience','工作经历'],['education','教育经历'],['projects','项目经验']],
    };
    const mapping = fieldMaps[scene] || [];
    mapping.forEach(([key, heading]) => {
      if (fd[key] && fd[key].trim()) {
        slides.push({ type: 'content', layout: 'content-top-bottom', title: heading, content: { body: fd[key] } });
      }
    });

    const dataKeys = ['metrics','competitors','budget','skills'];
    for (const dk of dataKeys) {
      if (fd[dk] && fd[dk].trim()) {
        slides.push({ type: 'data', layout: 'data-metrics', title: '关键数据', content: { items: fd[dk] } });
        break;
      }
    }

    slides.push({
      type: 'end', layout: 'end-center', title: '谢谢',
      content: { contact: fd.contact || '', author: fd.name || '' },
    });

    return slides;
  },

  _findTitleKey() {
    const m = {
      'work-report': 'period', 'product-launch': 'product_name',
      'business-plan': 'project_name', 'teaching': 'course_title',
      'event-planning': 'event_name', 'resume': 'name',
    };
    return m[this.state.scene] || 'title';
  },

  _applyCurrentTheme() {
    const s = this.state.style;
    document.documentElement.setAttribute('data-theme', s.color);
    document.documentElement.setAttribute('data-font', s.font);
    document.documentElement.setAttribute('data-shape', s.shape);
  },

  async _doExport() {
    const btn = document.getElementById('btn-next');
    btn.disabled = true;
    btn.textContent = '生成中...';
    const panel = document.querySelector('.export-panel');
    if (panel) {
      panel.innerHTML = '<div class="spinner"></div><p style="margin-top:20px">正在生成PPT文件...</p>';
    }

    try {
      await API.generatePPTX({
        scene: this.state.scene,
        title: this.state.formData[this._findTitleKey()] || '演示文稿',
        slides: this.state.slides,
        style: this.state.style,
      });
      if (panel) {
        panel.innerHTML = `<div class="check-icon">✅</div><h2>下载完成！</h2><p>PPT 文件已生成，请检查下载文件夹。</p>
          <button class="btn btn-primary" id="btn-restart">再来一个 →</button>`;
        document.getElementById('btn-restart').addEventListener('click', () => {
          this.state = { scene: null, formData: {}, style: { color:'deep-blue',font:'yahei',shape:'rounded',density:'moderate' }, slides: [] };
          localStorage.removeItem('ppt-toolkit-state');
          this._applyCurrentTheme();
          this.goTo(1);
        });
      }
    } catch (err) {
      if (panel) {
        panel.innerHTML = `<div class="check-icon">❌</div><h2>生成失败</h2><p>${err.message}</p>
          <button class="btn btn-primary" id="btn-retry">重试</button>`;
        document.getElementById('btn-retry').addEventListener('click', () => this._doExport());
      }
    } finally {
      btn.disabled = false;
      btn.textContent = '导出PPT ⬇️';
    }
  },
};
