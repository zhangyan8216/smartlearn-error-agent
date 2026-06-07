/**
 * 错题分析智能体 v2 — 全面优化版
 * 修复所有已知 bug，统一代码风格
 */

const API = '';

// ==================== 全局状态 ====================
const state = { analysis: null, questionId: null, variants: [] };

// ==================== Tab 切换（修复 critical bug: hidden 类未移除） ====================
function switchTab(name) {
    document.querySelectorAll('.tab-page').forEach(el => {
        el.classList.remove('active');
        el.classList.remove('hidden');  // ← 关键修复：移除 hidden
    });
    document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
    const page = document.getElementById(`tab-${name}`);
    const btn = document.querySelector(`[data-tab="${name}"]`);
    if (page) page.classList.add('active');
    if (btn) btn.classList.add('active');
    if (name === 'history') loadHistory();
    if (name === 'settings') loadSettings();
    if (name === 'collection') loadCollection();
    try { sessionStorage.setItem('activeTab', name); } catch {}
}

// ==================== Loading ====================
function showLoading(text, sub) {
    document.getElementById('loading-text').textContent = text || '正在处理...';
    document.getElementById('loading-sub').textContent = sub || 'AI 正在思考中，请稍候';
    document.getElementById('loading-overlay').classList.add('show');
}
function hideLoading() {
    document.getElementById('loading-overlay').classList.remove('show');
}

// ==================== Toast 通知（替代 alert） ====================
function toast(msg, type = 'info') {
    const div = document.createElement('div');
    div.style.cssText = `position:fixed;top:1rem;right:1rem;z-index:999;padding:0.75rem 1.25rem;border-radius:0.5rem;font-size:0.875rem;color:#fff;box-shadow:0 4px 12px rgba(0,0,0,0.15);animation:slideUp 0.3s ease-out;max-width:24rem;`;
    const colors = { info: '#3b82f6', success: '#10b981', error: '#ef4444', warning: '#f59e0b' };
    div.style.background = colors[type] || colors.info;
    div.textContent = msg;
    document.body.appendChild(div);
    setTimeout(() => { div.style.transition = 'opacity 0.3s'; div.style.opacity = '0'; setTimeout(() => div.remove(), 300); }, 3000);
}

// ==================== Status 消息 ====================
function showStatus(id, msg, type) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = msg;
    el.className = `status-msg show ${type || 'info'}`;
}
function hideStatus(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('show');
}
function showConfigStatus(msg, type) { showStatus('config-status', msg, type); }
function showDataStatus(msg, type) { showStatus('data-status', msg, type); }

// ==================== API 封装 ====================
async function apiPost(url, body) {
    const resp = await fetch(API + url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
    });
    if (!resp.ok) {
        let detail = '请求失败';
        try { detail = (await resp.json()).detail; } catch {}
        throw new Error(detail);
    }
    return resp.json();
}
async function apiGet(url) {
    const resp = await fetch(API + url);
    if (!resp.ok) throw new Error('请求失败');
    return resp.json();
}

// ==================== escHtml（高效版，不创建 DOM） ====================
function escHtml(s) {
    if (!s) return '';
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// ==================== LaTeX → HTML 数学渲染器 ====================
const MathRenderer = {
    // 主入口：text 中的 $...$ 和 $$...$$ 转为 HTML
    render(text) {
        if (!text) return '';
        // 分割文本和公式
        return text.replace(/\$\$([\s\S]*?)\$\$|\$([^$]+)\$/g, (match, block, inline) => {
            const latex = (block || inline || '').trim();
            if (!latex) return match;
            const html = this._toHTML(latex);
            return block
                ? `<div class="math-block">${html}</div>`
                : `<span class="math">${html}</span>`;
        });
    },

    // 将 LaTeX 表达式转为 HTML
    _toHTML(latex) {
        let s = latex;
        // 预处理
        s = s.replace(/\\\\/g, '§NL§');  // 换行保护
        s = s.replace(/\s+/g, ' ');

        // 递归解析
        const result = this._parseExpr(s);
        return result.replace(/§NL§/g, '<br>');
    },

    // 解析表达式（递归）
    _parseExpr(s) {
        let out = '';
        let i = 0;
        const len = s.length;

        while (i < len) {
            // 1) \frac{...}{...}
            if (s.startsWith('\\frac', i)) {
                const res = this._parseFrac(s, i);
                out += res.html; i = res.end; continue;
            }
            // 2) \sqrt{...} 或 \sqrt[n]{...}
            if (s.startsWith('\\sqrt', i)) {
                const res = this._parseSqrt(s, i);
                out += res.html; i = res.end; continue;
            }
            // 3) \left( ... \right)
            if (s.startsWith('\\left', i)) {
                const res = this._parseLeftRight(s, i);
                out += res.html; i = res.end; continue;
            }
            // 4) \text{...} 或 \mathrm{...} 或 \operatorname{...}
            if (/^\\(?:text|mathrm|operatorname)\b/.test(s.slice(i))) {
                const res = this._parseText(s, i);
                out += res.html; i = res.end; continue;
            }
            // 5) 命令（希腊字母、函数名、运算符等）
            if (s[i] === '\\') {
                const res = this._parseCommand(s, i);
                out += res.html; i = res.end; continue;
            }
            // 6) 上标
            if (s[i] === '^') {
                const res = this._parseSupSub(s, i + 1, 'sup');
                out += res.html; i = res.end; continue;
            }
            // 7) 下标
            if (s[i] === '_') {
                const res = this._parseSupSub(s, i + 1, 'sub');
                out += res.html; i = res.end; continue;
            }
            // 8) 花括号组
            if (s[i] === '{') {
                const res = this._parseGroup(s, i);
                out += res.html; i = res.end; continue;
            }
            // 9) 普通字符
            out += this._escChar(s[i]);
            i++;
        }
        return out;
    },

    // 解析 \frac{num}{den}
    _parseFrac(s, start) {
        let i = start + 5; // skip \frac
        const num = this._extractGroup(s, i); i = num.end;
        const den = this._extractGroup(s, i); i = den.end;
        return {
            html: `<span class="frac"><span class="num">${this._parseExpr(num.content)}</span><span class="den">${this._parseExpr(den.content)}</span></span>`,
            end: i
        };
    },

    // 解析 \sqrt{...} 或 \sqrt[n]{...}
    _parseSqrt(s, start) {
        let i = start + 5;
        let n = '';
        if (i < s.length && s[i] === '[') {
            const close = s.indexOf(']', i);
            if (close > -1) { n = s.slice(i + 1, close); i = close + 1; }
        }
        const body = this._extractGroup(s, i); i = body.end;
        const sign = n ? `<sup class="math-large" style="font-size:0.65em">${this._parseExpr(n)}</sup>√` : '√';
        return {
            html: `<span class="sqrt"><span class="sqrt-sign">${sign}</span>${this._parseExpr(body.content)}</span>`,
            end: i
        };
    },

    // 解析 \left( ... \right)
    _parseLeftRight(s, start) {
        let i = start + 5;
        const openChar = s[i] || '('; i++;
        // 找到匹配的 \right
        let depth = 1, body = '';
        while (i < s.length && depth > 0) {
            if (s.startsWith('\\left', i)) { depth++; i += 5; body += s[i] || ''; i++; continue; }
            if (s.startsWith('\\right', i)) { depth--; if (depth === 0) { i += 6; i++; break; } i += 6; body += s[i] || ''; i++; continue; }
            body += s[i]; i++;
        }
        const closeChar = ')';
        return {
            html: `<span class="bracket">${this._escBrace(openChar)}</span>${this._parseExpr(body)}<span class="bracket">${this._escBrace(closeChar)}</span>`,
            end: i
        };
    },

    // 解析 \text{...}
    _parseText(s, start) {
        const m = s.slice(start).match(/^\\(?:text|mathrm|operatorname)\s*/);
        let i = start + m[0].length;
        const body = this._extractGroup(s, i); i = body.end;
        return { html: `<span class="text">${this._escHtml(body.content)}</span>`, end: i };
    },

    // 解析命令（\alpha, \sin, \cdot, \geq 等）
    _parseCommand(s, start) {
        const m = s.slice(start).match(/^\\([a-zA-Z]+)/);
        if (!m) return { html: '\\', end: start + 1 };
        const cmd = m[1];
        const end = start + m[0].length;

        // 希腊字母
        const greek = {
            alpha:'α', beta:'β', gamma:'γ', delta:'δ', epsilon:'ε', zeta:'ζ', eta:'η',
            theta:'θ', iota:'ι', kappa:'κ', lambda:'λ', mu:'μ', nu:'ν', xi:'ξ',
            pi:'π', rho:'ρ', sigma:'σ', tau:'τ', upsilon:'υ', phi:'φ', chi:'χ',
            psi:'ψ', omega:'ω', varepsilon:'ε', varphi:'φ', vartheta:'ϑ',
            Alpha:'Α', Beta:'Β', Gamma:'Γ', Delta:'Δ', Theta:'Θ', Lambda:'Λ',
            Xi:'Ξ', Pi:'Π', Sigma:'Σ', Phi:'Φ', Psi:'Ψ', Omega:'Ω',
        };
        if (greek[cmd]) return { html: `<span class="math">${greek[cmd]}</span>`, end };

        // 函数名
        const funcs = ['sin','cos','tan','cot','sec','csc','arcsin','arccos','arctan',
                       'sinh','cosh','tanh','log','ln','lg','exp','lim','max','min','sup','inf',
                       'det','dim','arg','hom','ker','deg','gcd','Pr'];
        if (funcs.includes(cmd)) return { html: `<span class="func">${cmd}</span>`, end };

        // 运算符和符号
        const symbols = {
            cdot:'·', times:'×', div:'÷', pm:'±', mp:'∓',
            leq:'≤', geq:'≥', neq:'≠', approx:'≈', equiv:'≡', sim:'∼',
            ll:'≪', gg:'≫', subset:'⊂', supset:'⊃', subseteq:'⊆', supseteq:'⊇',
            in:'∈', notin:'∉', ni:'∋',
            cup:'∪', cap:'∩', setminus:'∖',
            forall:'∀', exists:'∃', neg:'¬', lnot:'¬',
            infty:'∞', partial:'∂', nabla:'∇',
            ldots:'…', cdots:'⋯', vdots:'⋮', ddots:'⋱',
            leftarrow:'←', rightarrow:'→', Leftarrow:'⇐', Rightarrow:'⇒',
            leftrightarrow:'↔', Leftrightarrow:'⇔',
            mapsto:'↦', to:'→',
            int:'∫', iint:'∬', iiint:'∭', oint:'∮',
            sum:'∑', prod:'∏', coprod:'∐',
            prime:'′', ell:'ℓ', hbar:'ℏ',
            quad:' ', qquad:' ',
            ',' : ' ', ';' : ' ', '!' : '', ':' : ' ',
        };
        if (symbols[cmd] !== undefined) {
            const isBigOp = ['int','iint','iiint','oint','sum','prod','coprod'].includes(cmd);
            const cls = isBigOp ? 'op math-large' : 'op';
            return { html: `<span class="${cls}">${symbols[cmd]}</span>`, end };
        }

        // \left, \right 已在上层处理
        if (cmd === 'left' || cmd === 'right') return { html: '', end };

        // 未知命令：原样显示
        return { html: `<span class="op">${cmd}</span>`, end };
    },

    // 解析上标或下标
    _parseSupSub(s, start, tag) {
        // 跳过空格
        let i = start;
        while (i < s.length && s[i] === ' ') i++;
        if (i >= s.length) return { html: '', end: i };

        let content;
        if (s[i] === '{') {
            const g = this._extractGroup(s, i);
            content = this._parseExpr(g.content);
            i = g.end;
        } else {
            content = this._escChar(s[i]);
            i++;
        }
        return { html: `<${tag}>${content}</${tag}>`, end: i };
    },

    // 解析花括号组 {...}
    _parseGroup(s, start) {
        if (s[start] !== '{') return { html: this._escChar(s[start]), end: start + 1 };
        const g = this._extractGroup(s, start);
        return { html: this._parseExpr(g.content), end: g.end };
    },

    // 提取匹配花括号内容
    _extractGroup(s, start) {
        if (start >= s.length || s[start] !== '{') {
            // 单字符
            return { content: s[start] || '', end: start + 1 };
        }
        let depth = 0, i = start, content = '';
        while (i < s.length) {
            if (s[i] === '{') depth++;
            else if (s[i] === '}') { depth--; if (depth === 0) { i++; break; } }
            if (depth > 0) content += s[i];
            i++;
        }
        return { content, end: i };
    },

    // HTML 转义
    _escHtml(s) {
        return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    },
    // 特殊字符转义
    _escChar(c) {
        if (c === '&') return '&amp;';
        if (c === '<') return '&lt;';
        if (c === '>') return '&gt;';
        if (c === ' ') return ' ';
        return c;
    },
    _escBrace(c) {
        const map = { '(': '(', ')': ')', '[': '[', ']': ']', '{': '{', '}': '}', '|': '|' };
        return map[c] || c;
    },
};

// ==================== 图片上传 & OCR ====================
function previewImage(input) {
    const file = input.files[0];
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) { toast('图片不能超过 10MB', 'warning'); return; }
    const reader = new FileReader();
    reader.onload = (e) => {
        const img = document.getElementById('image-preview');
        img.src = e.target.result;
        img.classList.remove('hidden');
        document.getElementById('upload-placeholder').classList.add('hidden');
    };
    reader.readAsDataURL(file);
}

const uploadArea = document.getElementById('upload-area');
if (uploadArea) {
    uploadArea.addEventListener('click', () => document.getElementById('image-input').click());
    uploadArea.addEventListener('dragover', (e) => { e.preventDefault(); uploadArea.classList.add('dragover'); });
    uploadArea.addEventListener('dragleave', () => uploadArea.classList.remove('dragover'));
    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault(); uploadArea.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        if (file && file.type.startsWith('image/')) {
            document.getElementById('image-input').files = e.dataTransfer.files;
            previewImage(document.getElementById('image-input'));
        }
    });
}

async function doOCR() {
    const input = document.getElementById('image-input');
    if (!input.files[0]) { showStatus('ocr-status', '⚠️ 请先上传图片', 'warning'); return; }
    const btn = document.getElementById('ocr-btn');
    btn.disabled = true; btn.textContent = '🔄 识别中...';
    showStatus('ocr-status', '🔄 正在识别...', 'info');
    try {
        const fd = new FormData(); fd.append('file', input.files[0]);
        const resp = await fetch(API + '/api/ocr', { method: 'POST', body: fd });
        if (!resp.ok) { let d = 'OCR 失败'; try { d = (await resp.json()).detail; } catch {} throw new Error(d); }
        const data = await resp.json();
        document.getElementById('question-text').value = data.text;
        showStatus('ocr-status', `✅ 识别完成（${data.backend}，置信度 ${(data.confidence * 100).toFixed(1)}%）`, 'success');
    } catch (e) { showStatus('ocr-status', `❌ ${e.message}`, 'error'); }
    finally { btn.disabled = false; btn.textContent = '🔍 识别文字'; }
}

// ==================== 分析 ====================
async function doAnalyze() {
    const q = document.getElementById('question-text').value.trim();
    if (!q) { toast('请输入题目内容', 'warning'); return; }
    const btn = document.getElementById('analyze-btn');
    btn.disabled = true;
    showLoading('正在分析题目...', 'AI 老师正在深度分析你的错题');
    try {
        const data = await apiPost('/api/analyze', {
            question_text: q,
            wrong_answer: document.getElementById('wrong-answer').value.trim(),
            subject: document.getElementById('subject-select').value,
        });
        state.analysis = data.analysis;
        state.questionId = data.question_id;
        renderAnalysis(data.analysis);
        switchTab('analysis');
        toast('分析完成！', 'success');
    } catch (e) { toast('分析失败: ' + e.message, 'error'); }
    finally { hideLoading(); btn.disabled = false; }
}

function renderAnalysis(a) {
    document.getElementById('analysis-placeholder').classList.add('hidden');
    document.getElementById('analysis-result').classList.remove('hidden');

    document.getElementById('a-subject').textContent = a.subject || '-';
    document.getElementById('a-error-type').textContent = a.error_type || '-';
    document.getElementById('a-difficulty').textContent = '⭐'.repeat(a.difficulty || 0) + '☆'.repeat(5 - (a.difficulty || 0));
    document.getElementById('a-knowledge').textContent = (a.knowledge_points || []).join('、') || '-';

    // ← 修复: renderMath 已内置 HTML 转义，外层不能再套 escHtml
    document.getElementById('a-error-analysis').innerHTML = MathRenderer.render(a.error_analysis || '-');
    document.getElementById('a-solution').innerHTML = MathRenderer.render(a.correct_solution || '-');
    document.getElementById('a-concepts').innerHTML = MathRenderer.render(a.key_concepts || '-');
    document.getElementById('a-review').innerHTML = MathRenderer.render(a.suggested_review || '-');

    // 图形
    renderGraph(a.graph);
}

function renderGraph(graph) {
    const section = document.getElementById('graph-section');
    if (!graph || graph.type === 'none' || !graph.expressions || graph.expressions.length === 0) {
        section.classList.add('hidden'); return;
    }
    section.classList.remove('hidden');
    document.getElementById('graph-desc').textContent = graph.description || '';
    requestAnimationFrame(() => {
        try { if (typeof GraphEngine !== 'undefined') GraphEngine.draw('analysis-graph', graph); }
        catch (e) { console.error('Graph error:', e); }
    });
    const stepsDiv = document.getElementById('animate-steps');
    if (graph.animate_steps && graph.animate_steps.length > 0) stepsDiv.classList.remove('hidden');
    else stepsDiv.classList.add('hidden');
}

async function playAnimateSteps() {
    const graph = state.analysis?.graph;
    if (!graph || typeof GraphEngine === 'undefined') return;
    const btn = document.getElementById('animate-btn');
    const status = document.getElementById('animate-status');
    btn.disabled = true; btn.textContent = '⏳ 播放中...';
    try {
        await GraphEngine.animate('analysis-graph', graph, (i, text) => { status.textContent = `步骤 ${i + 1}: ${text}`; });
        status.textContent = '✅ 动画播放完成';
    } catch (e) { status.textContent = '播放失败: ' + e.message; }
    finally { btn.disabled = false; btn.textContent = '▶️ 重新播放'; }
}

// ==================== 变式题生成 ====================
async function doGenerate() {
    if (!state.analysis || !state.questionId) { toast('请先分析题目', 'warning'); return; }
    const btn = document.getElementById('generate-btn');
    btn.disabled = true;
    showLoading('正在生成变式题...', 'AI 老师正在出题');
    try {
        const data = await apiPost('/api/generate', { analysis: state.analysis, question_id: state.questionId, count: 3 });
        state.variants = data.variants;
        renderVariants(data.variants);
        switchTab('training');
        toast(`已生成 ${data.variants.length} 道变式题`, 'success');
    } catch (e) { toast('生成失败: ' + e.message, 'error'); }
    finally { hideLoading(); btn.disabled = false; }
}

function renderVariants(variants) {
    const container = document.getElementById('training-variants');
    document.getElementById('training-placeholder').classList.add('hidden');
    container.classList.remove('hidden');
    container.innerHTML = '';
    if (!variants || variants.length === 0) {
        container.innerHTML = '<p class="text-center text-muted" style="padding:2rem 0">暂无变式题</p>'; return;
    }
    variants.forEach((v, idx) => {
        const card = document.createElement('div');
        card.className = 'variant-card';
        const typeColors = { '数值变式':'badge-blue','条件变式':'badge-purple','逆向变式':'badge-rose','综合变式':'badge-green' };
        card.innerHTML = `
            <div class="variant-header">
                <h3 class="font-bold">变式题 ${idx + 1}</h3>
                <span class="variant-badge ${typeColors[v.variant_type] || 'badge-gray'}">${escHtml(v.variant_type || '变式')}</span>
                <span class="text-sm" style="color:#f59e0b">${'⭐'.repeat(v.difficulty || 0)}${'☆'.repeat(5 - (v.difficulty || 0))}</span>
            </div>
            <div class="variant-question">${escHtml(v.question_text)}</div>
            <div class="variant-actions">
                <input type="text" id="answer-${idx}" placeholder="输入你的答案...">
                <button onclick="submitAnswer(${idx})" class="btn btn-primary btn-sm" id="submit-btn-${idx}">提交</button>
                <button onclick="showHint(${idx})" class="btn btn-sm" style="background:#f59e0b;color:#fff" id="hint-btn-${idx}">💡 提示</button>
                <button onclick="showSolution(${idx})" class="btn btn-ghost btn-sm">📖 解析</button>
            </div>
            <div id="feedback-${idx}" class="variant-feedback" style="display:none"></div>
            <div id="hint-${idx}" class="variant-hint" style="display:none"></div>
            <div id="solution-${idx}" class="variant-solution" style="display:none">
                <div class="font-medium mb-2">解题步骤：</div>
                <div class="pre-wrap">${(v.solution_steps || []).map((s, i) => `${i + 1}. ${escHtml(s)}`).join('\n')}</div>
                <div class="mt-2 pt-2" style="border-top:1px solid #bfdbfe"><strong>答案：</strong>${escHtml(v.answer || '-')}</div>
            </div>
        `;
        container.appendChild(card);
    });
}

async function submitAnswer(idx) {
    const answer = document.getElementById(`answer-${idx}`).value.trim();
    if (!answer) { toast('请输入答案', 'warning'); return; }
    const v = state.variants[idx];
    const fb = document.getElementById(`feedback-${idx}`);
    const btn = document.getElementById(`submit-btn-${idx}`);
    btn.disabled = true;
    fb.style.display = 'block'; fb.className = 'variant-feedback pending'; fb.textContent = '🔄 AI 正在评判...';
    try {
        const result = await apiPost('/api/judge', { question_text: v.question_text, correct_answer: v.answer, student_answer: answer });
        if (result.is_correct) {
            fb.className = 'variant-feedback correct';
            fb.innerHTML = `<strong>✅ 回答正确！</strong><br>${escHtml(result.feedback)}`;
        } else {
            fb.className = 'variant-feedback wrong';
            fb.innerHTML = `<strong>❌ 回答错误</strong><br>${escHtml(result.feedback)}`;
        }
    } catch (e) { fb.className = 'variant-feedback wrong'; fb.textContent = '评判失败: ' + e.message; }
    finally { btn.disabled = false; }
}

async function showHint(idx) {
    const hintEl = document.getElementById(`hint-${idx}`);
    const btn = document.getElementById(`hint-btn-${idx}`);
    if (hintEl.style.display !== 'none') { hintEl.style.display = 'none'; return; }
    const v = state.variants[idx];
    if (v.hint) { hintEl.innerHTML = `<strong>💡 提示：</strong><br>${escHtml(v.hint)}`; hintEl.style.display = 'block'; return; }
    hintEl.style.display = 'block'; hintEl.textContent = '🔄 正在生成提示...';
    btn.disabled = true;
    try {
        const data = await apiPost('/api/hint', { question_text: v.question_text, student_attempt: document.getElementById(`answer-${idx}`).value.trim() });
        hintEl.innerHTML = `<strong>💡 提示：</strong><br>${escHtml(data.hint)}`;
    } catch (e) { hintEl.textContent = '生成失败: ' + e.message; }
    finally { btn.disabled = false; }
}

function showSolution(idx) {
    const el = document.getElementById(`solution-${idx}`);
    el.style.display = el.style.display === 'none' ? 'block' : 'none';
}

// ==================== 错题锦集 ====================
let collectionData = [];

async function loadCollection() {
    const filter = document.getElementById('collection-filter')?.value || '';
    const list = document.getElementById('collection-list');
    list.innerHTML = '<p class="text-center text-muted" style="padding:2rem 0">🔄 加载中...</p>';
    try {
        const url = filter ? `/api/collection?subject=${encodeURIComponent(filter)}` : '/api/collection';
        const data = await apiGet(url);
        collectionData = data.items || [];
        const stats = document.getElementById('collection-stats');
        if (collectionData.length > 0) {
            stats.classList.remove('hidden');
            document.getElementById('cs-total').textContent = collectionData.length;
            const types = new Set(collectionData.map(i => i.analysis?.error_type).filter(Boolean));
            document.getElementById('cs-types').textContent = types.size;
            document.getElementById('cs-variants').textContent = collectionData.reduce((s, i) => s + (i.variant_count || 0), 0);
        } else { stats.classList.add('hidden'); }
        if (collectionData.length === 0) {
            list.innerHTML = '<div class="text-center" style="padding:3rem 0"><div style="font-size:2.5rem;margin-bottom:0.75rem">📭</div><p class="text-muted">暂无错题记录</p><p class="text-xs text-muted">在「录入错题」中分析题目后会自动收录</p></div>';
            return;
        }
        const subjectColors = { '数学':'badge-blue','物理':'badge-purple','化学':'badge-green' };
        const errorColors = { '计算错误':'variant-feedback wrong','概念混淆':'badge-amber','方法错误':'badge-purple','审题不清':'badge-blue','知识点缺失':'badge-gray' };
        list.innerHTML = collectionData.map(item => {
            const a = item.analysis || {};
            const short = (item.question_text || '').substring(0, 80);
            const diff = a.difficulty ? '⭐'.repeat(a.difficulty) : '';
            return `<div class="collection-item" onclick="showCollectionDetail(${item.id})">
                <div class="meta">
                    <span class="variant-badge ${subjectColors[item.subject] || 'badge-gray'}">${escHtml(item.subject || '未分类')}</span>
                    <span class="variant-badge badge-gray">${escHtml(a.error_type || '-')}</span>
                    <span class="text-xs" style="color:#f59e0b">${diff}</span>
                    <span class="text-xs text-muted">#${item.id}</span>
                </div>
                <div class="preview">${escHtml(short)}</div>
                <div class="footer">${escHtml((item.created_at || '').substring(0, 16))} · ${item.variant_count || 0} 道变式题</div>
            </div>`;
        }).join('');
    } catch (e) { list.innerHTML = `<p class="text-center text-danger" style="padding:2rem 0">加载失败: ${escHtml(e.message)}</p>`; }
}

async function showCollectionDetail(qid) {
    const modal = document.getElementById('collection-detail');
    const content = document.getElementById('detail-content');
    modal.classList.add('show');
    content.innerHTML = '<p class="text-center text-muted" style="padding:2rem 0">🔄 加载中...</p>';
    try {
        const data = await apiGet(`/api/question/${qid}`);
        const q = data.question || {}, a = data.analysis || {}, variants = data.variants || [];
        let html = `<div class="analysis-section border-blue" style="margin-bottom:1rem"><div class="section-title">📝 题目内容</div><div class="section-body">${escHtml(q.question_text)}</div></div>`;
        if (a.subject) {
            html += `<div class="stat-grid"><div class="stat-card stat-blue"><div class="label">学科</div><div class="value">${escHtml(a.subject)}</div></div><div class="stat-card stat-purple"><div class="label">错误类型</div><div class="value">${escHtml(a.error_type || '-')}</div></div><div class="stat-card stat-amber"><div class="label">难度</div><div class="value">${'⭐'.repeat(a.difficulty || 0)}</div></div></div>`;
        }
        if (a.error_analysis) html += `<div class="analysis-section border-red"><div class="section-title">❌ 错误分析</div><div class="section-body">${MathRenderer.render(a.error_analysis)}</div></div>`;
        if (a.correct_solution) html += `<div class="analysis-section border-green"><div class="section-title">✅ 正确解法</div><div class="section-body">${MathRenderer.render(a.correct_solution)}</div></div>`;
        if (a.key_concepts) html += `<div class="analysis-section border-blue"><div class="section-title">💡 核心知识点</div><div class="section-body">${MathRenderer.render(a.key_concepts)}</div></div>`;
        if (variants.length > 0) {
            html += `<div class="pt-4" style="border-top:1px solid #e5e7eb"><div class="font-medium text-sm mb-2">💪 已生成 ${variants.length} 道变式题</div>`;
            variants.forEach((v, i) => { html += `<div class="variant-question mb-2" style="font-size:0.8rem"><div class="font-medium" style="color:#059669">变式${i+1}: ${escHtml(v.variant_type||'')}</div>${escHtml((v.question_text||'').substring(0,100))}</div>`; });
            html += '</div>';
        }
        content.innerHTML = html;
        window._currentDetailId = qid;
    } catch (e) { content.innerHTML = `<p class="text-center text-danger" style="padding:2rem 0">加载失败: ${escHtml(e.message)}</p>`; }
}

function closeCollectionDetail() { document.getElementById('collection-detail').classList.remove('show'); }

async function regenerateFromDetail() {
    const id = window._currentDetailId;
    if (!id) return;
    const btn = document.getElementById('regen-btn');
    btn.disabled = true;
    showLoading('正在生成变式题...', 'AI 老师正在出题');
    try {
        const data = await apiPost(`/api/regenerate?question_id=${id}`, {});
        hideLoading();
        showCollectionDetail(id);
        loadCollection();
        toast(`成功生成 ${data.variants?.length || 0} 道新变式题！`, 'success');
    } catch (e) { hideLoading(); toast('生成失败: ' + e.message, 'error'); }
    finally { btn.disabled = false; }
}

// ==================== 学习进度 ====================
async function loadHistory() {
    try {
        const data = await apiGet('/api/history');
        const p = data.progress || {};
        document.getElementById('stat-questions').textContent = p.total_questions || 0;
        document.getElementById('stat-variants').textContent = p.total_variants || 0;
        document.getElementById('stat-attempts').textContent = p.total_attempts || 0;
        document.getElementById('stat-accuracy').textContent = (p.accuracy || 0) + '%';
        renderBarChart('chart-error-types', 'error-type-legend', data.error_types || [], 'error_type');
        renderBarChart('chart-subjects', 'subject-legend', data.subjects || [], 'subject');
        renderHistoryTable(data.recent || []);
    } catch (e) { toast('加载历史失败: ' + e.message, 'error'); }
}

function renderBarChart(canvasId, legendId, stats, keyField) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    canvas.width = canvas.offsetWidth * 2; canvas.height = 400;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth, h = 200;
    ctx.clearRect(0, 0, w, h);
    if (!stats.length) {
        ctx.fillStyle = '#9ca3af'; ctx.font = '13px sans-serif'; ctx.textAlign = 'center';
        ctx.fillText('暂无数据', w / 2, h / 2); return;
    }
    const colors = ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4'];
    const max = Math.max(...stats.map(s => s.count), 1);
    const barW = Math.min(50, (w - 60) / stats.length - 8);
    stats.forEach((s, i) => {
        const x = 30 + i * (barW + 8);
        const barH = (s.count / max) * (h - 50);
        const y = h - 30 - barH;
        ctx.fillStyle = colors[i % colors.length];
        ctx.beginPath(); ctx.roundRect(x, y, barW, barH, [3, 3, 0, 0]); ctx.fill();
        ctx.fillStyle = '#374151'; ctx.font = '10px sans-serif'; ctx.textAlign = 'center';
        ctx.fillText(s.count, x + barW / 2, y - 4);
    });
    const legendEl = document.getElementById(legendId);
    if (legendEl) legendEl.innerHTML = stats.map((s, i) => `<span style="color:${colors[i%colors.length]}">●</span> ${escHtml(s[keyField]||'未知')}(${s.count})`).join('  ');
}

function renderHistoryTable(recent) {
    const tbody = document.getElementById('history-table');
    if (!tbody) return;
    if (!recent.length) { tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted" style="padding:2rem">暂无记录</td></tr>'; return; }
    tbody.innerHTML = recent.map(r => `<tr><td>${r.id}</td><td class="truncate" style="max-width:20rem">${escHtml((r.question_text||'').substring(0, 60))}</td><td><span class="variant-badge badge-blue">${escHtml(r.subject||'-')}</span></td><td><span class="variant-badge badge-gray">${escHtml(r.error_type||'-')}</span></td><td style="color:#f59e0b">${'⭐'.repeat(r.difficulty||0)}</td><td class="text-xs text-muted">${escHtml((r.created_at||'').substring(0,16))}</td></tr>`).join('');
}

// ==================== 设置 ====================
const PRESETS = {
    mimo:     { provider:'mimo', model:'mimo-v2.5-pro', url:'https://token-plan-cn.xiaomimimo.com/v1', models:['mimo-v2.5-pro','mimo-v2-flash'] },
    deepseek: { provider:'deepseek', model:'deepseek-chat', url:'https://api.deepseek.com', models:['deepseek-chat','deepseek-reasoner'] },
    openai:   { provider:'openai', model:'gpt-4o', url:'https://api.openai.com/v1', models:['gpt-4o','gpt-4o-mini','gpt-3.5-turbo'] },
    ollama:   { provider:'ollama', model:'qwen2.5:7b', url:'http://localhost:11434/v1', models:['qwen2.5:7b','qwen2.5:14b','llama3.1:8b'] },
    claude:   { provider:'claude', model:'claude-3-5-sonnet-20241022', url:'https://api.anthropic.com/v1', models:['claude-3-5-sonnet-20241022','claude-3-haiku-20240307'] },
};

function applyPreset(key) {
    const p = PRESETS[key]; if (!p) return;
    document.getElementById('s-provider').value = p.provider;
    document.getElementById('s-model').value = p.model;
    document.getElementById('s-base-url').value = p.url;
    updateModelDropdown(p.provider);
    showConfigStatus(`✅ 已填入 ${key.toUpperCase()} 配置，请输入 API Key 后保存`, 'info');
    try { localStorage.setItem('llm_settings', JSON.stringify({ provider:p.provider, model:p.model, base_url:p.url, api_key:'' })); } catch {}
}

function onProviderChange(provider) {
    for (const p of Object.values(PRESETS)) {
        if (p.provider === provider) { document.getElementById('s-base-url').value = p.url; break; }
    }
    updateModelDropdown(provider);
}

function updateModelDropdown(provider) {
    const sel = document.getElementById('s-model-select');
    if (!sel) return;
    sel.innerHTML = '<option value="">选择推荐模型...</option>';
    for (const p of Object.values(PRESETS)) {
        if (p.provider === provider) {
            p.models.forEach(m => { const o = document.createElement('option'); o.value = m; o.textContent = m; sel.appendChild(o); });
            break;
        }
    }
}

async function loadSettings() {
    try {
        const data = await apiGet('/api/settings');
        const llm = data.llm || {};
        document.getElementById('s-provider').value = llm.provider || 'mimo';
        document.getElementById('s-model').value = llm.model || '';
        document.getElementById('s-base-url').value = llm.base_url || '';
        document.getElementById('s-api-key').value = llm.api_key || '';
        updateModelDropdown(llm.provider || 'mimo');
    } catch (e) { toast('加载设置失败', 'error'); }
}

async function testLLM() {
    showConfigStatus('🔄 正在测试连接...', 'info');
    const start = Date.now();
    try {
        const data = await apiGet('/api/test-llm');
        const latency = data.latency_ms || (Date.now() - start);
        if (data.success) showConfigStatus(`✅ ${data.message}  |  延迟 ${latency}ms  |  模型 ${escHtml(data.model)}`, 'success');
        else showConfigStatus('❌ ' + data.message, 'error');
    } catch (e) { showConfigStatus('❌ 连接失败: ' + e.message, 'error'); }
}

async function saveSettings() {
    try {
        await apiPost('/api/settings', {
            provider: document.getElementById('s-provider').value,
            model: document.getElementById('s-model').value,
            base_url: document.getElementById('s-base-url').value,
            api_key: document.getElementById('s-api-key').value,
        });
        showConfigStatus('✅ 配置已保存并生效', 'success');
        try {
            localStorage.setItem('llm_settings', JSON.stringify({
                provider: document.getElementById('s-provider').value,
                model: document.getElementById('s-model').value,
                base_url: document.getElementById('s-base-url').value,
                api_key: document.getElementById('s-api-key').value,
            }));
        } catch {}
    } catch (e) { showConfigStatus('❌ 保存失败: ' + e.message, 'error'); }
}

async function exportData() {
    try {
        const data = await apiGet('/api/export');
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
        a.download = `题库导出_${new Date().toISOString().slice(0,10)}.json`; a.click();
        URL.revokeObjectURL(a.href);
        showDataStatus('✅ 导出成功', 'success');
    } catch (e) { showDataStatus('❌ 导出失败: ' + e.message, 'error'); }
}

async function clearData() {
    if (!confirm('确定要清空所有数据吗？此操作不可恢复！')) return;
    try {
        await apiPost('/api/clear', {});
        showDataStatus('✅ 数据已清空', 'success');
        loadCollection(); loadHistory();
    } catch (e) { showDataStatus('❌ ' + e.message, 'error'); }
}

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', () => {
    // 恢复设置
    try {
        const saved = localStorage.getItem('llm_settings');
        if (saved) {
            const s = JSON.parse(saved);
            if (s.provider) document.getElementById('s-provider').value = s.provider;
            if (s.model) document.getElementById('s-model').value = s.model;
            if (s.base_url) document.getElementById('s-base-url').value = s.base_url;
            if (s.api_key) document.getElementById('s-api-key').value = s.api_key;
            if (s.provider) updateModelDropdown(s.provider);
        }
    } catch {}

    // 恢复 Tab
    try { const t = sessionStorage.getItem('activeTab'); if (t && t !== 'input') switchTab(t); } catch {}

    // 测试连接（带超时）
    const ctrl = new AbortController();
    setTimeout(() => ctrl.abort(), 8000);
    fetch(API + '/api/test-llm', { signal: ctrl.signal }).then(r => r.json()).then(data => {
        const el = document.getElementById('llm-status');
        if (data.success) { el.className = 'navbar-status ok'; el.textContent = '✅ 已连接'; }
        else { el.className = 'navbar-status err'; el.textContent = '❌ 未连接'; }
    }).catch(() => {
        document.getElementById('llm-status').textContent = '⚠️ 服务不可用';
    });
});
