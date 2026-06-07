/**
 * 数形结合绘图引擎
 * 纯 Canvas API 实现，零外部依赖
 * 支持：函数曲线、坐标轴、关键点标注、几何图形、逐步动画
 */

const GraphEngine = {
    // ==================== 颜色配置 ====================
    COLORS: {
        grid: '#e5e7eb',
        axis: '#374151',
        curve: ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6'],
        point: '#ef4444',
        pointFill: '#fef2f2',
        label: '#1f2937',
        bg: '#ffffff',
        stepBg: ['#eff6ff', '#f0fdf4', '#fffbeb', '#faf5ff', '#fef2f2'],
    },

    // ==================== 主入口 ====================
    /**
     * 绘制完整的数学图形
     * @param {string|HTMLCanvasElement} canvasOrId - Canvas 元素或 ID
     * @param {object} graphData - 来自 LLM 的 graph 数据
     */
    draw(canvasOrId, graphData) {
        const canvas = typeof canvasOrId === 'string'
            ? document.getElementById(canvasOrId) : canvasOrId;
        if (!canvas || !graphData || graphData.type === 'none') return;

        const ctx = canvas.getContext('2d');
        const W = canvas.width = canvas.offsetWidth * 2;  // 高清
        const H = canvas.height = canvas.offsetHeight * 2;
        ctx.scale(2, 2);
        const w = W / 2, h = H / 2;

        const xRange = graphData.x_range || [-5, 5];
        const yRange = graphData.y_range || [-5, 5];

        // 清空 + 白底
        ctx.fillStyle = this.COLORS.bg;
        ctx.fillRect(0, 0, w, h);

        // 绘制坐标系
        this._drawGrid(ctx, w, h, xRange, yRange);
        this._drawAxes(ctx, w, h, xRange, yRange);

        // 绘制函数曲线
        const expressions = graphData.expressions || [];
        expressions.forEach((expr, i) => {
            this._drawFunction(ctx, w, h, xRange, yRange, expr, i);
        });

        // 标注关键点
        const points = graphData.points || [];
        this._drawPoints(ctx, w, h, xRange, yRange, points);

        // 图形说明
        if (graphData.description) {
            this._drawDescription(ctx, w, graphData.description);
        }
    },

    // ==================== 动画模式 ====================
    /**
     * 逐步动画展示
     * @param {string|HTMLCanvasElement} canvasOrId
     * @param {object} graphData
     * @param {function} onStep - 回调 (stepIndex, stepText)
     */
    async animate(canvasOrId, graphData, onStep) {
        const canvas = typeof canvasOrId === 'string'
            ? document.getElementById(canvasOrId) : canvasOrId;
        if (!canvas || !graphData) return;

        const steps = graphData.animate_steps || [];
        const points = graphData.points || [];
        const expressions = graphData.expressions || [];
        const xRange = graphData.x_range || [-5, 5];
        const yRange = graphData.y_range || [-5, 5];
        const ctx = canvas.getContext('2d');
        const W = canvas.width = canvas.offsetWidth * 2;
        const H = canvas.height = canvas.offsetHeight * 2;
        ctx.scale(2, 2);
        const w = W / 2, h = H / 2;

        // Step 0: 坐标系
        ctx.fillStyle = this.COLORS.bg;
        ctx.fillRect(0, 0, w, h);
        this._drawGrid(ctx, w, h, xRange, yRange);
        this._drawAxes(ctx, w, h, xRange, yRange);
        if (onStep) onStep(0, '建立坐标系');
        await this._sleep(600);

        // Step 1: 画函数曲线
        for (let i = 0; i < expressions.length; i++) {
            this._drawFunction(ctx, w, h, xRange, yRange, expressions[i], i);
            if (onStep) onStep(1, `绘制函数 ${expressions[i]}`);
            await this._sleep(500);
        }

        // Step 2+: 逐步标注关键点
        for (let i = 0; i < points.length; i++) {
            this._drawSinglePoint(ctx, w, h, xRange, yRange, points[i], i);
            const label = points[i][2] || `(${points[i][0]}, ${points[i][1]})`;
            if (onStep) onStep(2 + i, `标注关键点 ${label}`);
            await this._sleep(400);
        }

        // 最终：显示说明
        if (graphData.description) {
            this._drawDescription(ctx, w, graphData.description);
        }
        if (onStep) onStep(steps.length + 2, '完成');
    },

    // ==================== 坐标系绘制 ====================
    _drawGrid(ctx, w, h, xRange, yRange) {
        ctx.strokeStyle = this.COLORS.grid;
        ctx.lineWidth = 0.5;
        const [xMin, xMax] = xRange;
        const [yMin, yMax] = yRange;

        // 竖线
        for (let x = Math.ceil(xMin); x <= xMax; x++) {
            if (x === 0) continue;
            const px = this._xToPixel(x, w, xRange);
            ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, h); ctx.stroke();
        }
        // 横线
        for (let y = Math.ceil(yMin); y <= yMax; y++) {
            if (y === 0) continue;
            const py = this._yToPixel(y, h, yRange);
            ctx.beginPath(); ctx.moveTo(0, py); ctx.lineTo(w, py); ctx.stroke();
        }
    },

    _drawAxes(ctx, w, h, xRange, yRange) {
        const [xMin, xMax] = xRange;
        const [yMin, yMax] = yRange;

        ctx.strokeStyle = this.COLORS.axis;
        ctx.lineWidth = 1.5;
        ctx.fillStyle = this.COLORS.label;
        ctx.font = '11px sans-serif';

        // X 轴
        if (yMin <= 0 && yMax >= 0) {
            const py = this._yToPixel(0, h, yRange);
            ctx.beginPath(); ctx.moveTo(0, py); ctx.lineTo(w, py); ctx.stroke();
            // 刻度
            for (let x = Math.ceil(xMin); x <= xMax; x++) {
                if (x === 0) continue;
                const px = this._xToPixel(x, w, xRange);
                ctx.beginPath(); ctx.moveTo(px, py - 3); ctx.lineTo(px, py + 3); ctx.stroke();
                ctx.textAlign = 'center'; ctx.fillText(x, px, py + 14);
            }
        }

        // Y 轴
        if (xMin <= 0 && xMax >= 0) {
            const px = this._xToPixel(0, w, xRange);
            ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, h); ctx.stroke();
            // 刻度
            for (let y = Math.ceil(yMin); y <= yMax; y++) {
                if (y === 0) continue;
                const py = this._yToPixel(y, h, yRange);
                ctx.beginPath(); ctx.moveTo(px - 3, py); ctx.lineTo(px + 3, py); ctx.stroke();
                ctx.textAlign = 'right'; ctx.fillText(y, px - 6, py + 4);
            }
        }

        // 原点
        if (xMin <= 0 && xMax >= 0 && yMin <= 0 && yMax >= 0) {
            const ox = this._xToPixel(0, w, xRange);
            const oy = this._yToPixel(0, h, yRange);
            ctx.textAlign = 'right'; ctx.fillText('O', ox - 5, oy + 14);
        }

        // 箭头
        ctx.fillStyle = this.COLORS.axis;
        if (yMin <= 0 && yMax >= 0) {
            const py = this._yToPixel(0, h, yRange);
            ctx.beginPath(); ctx.moveTo(w - 2, py); ctx.lineTo(w - 8, py - 4); ctx.lineTo(w - 8, py + 4); ctx.fill();
        }
        if (xMin <= 0 && xMax >= 0) {
            const px = this._xToPixel(0, w, xRange);
            ctx.beginPath(); ctx.moveTo(px, 2); ctx.lineTo(px - 4, 8); ctx.lineTo(px + 4, 8); ctx.fill();
        }
    },

    // ==================== 函数曲线绘制 ====================
    _drawFunction(ctx, w, h, xRange, yRange, exprStr, colorIdx) {
        const fn = this._parseExpression(exprStr);
        if (!fn) return;

        const color = this.COLORS.curve[colorIdx % this.COLORS.curve.length];
        const [xMin, xMax] = xRange;
        const step = (xMax - xMin) / (w * 2);  // 高精度采样

        ctx.strokeStyle = color;
        ctx.lineWidth = 2.5;
        ctx.lineJoin = 'round';
        ctx.beginPath();

        let started = false;
        let prevY = null;

        for (let x = xMin; x <= xMax; x += step) {
            let y;
            try { y = fn(x); } catch { continue; }
            if (!isFinite(y) || Math.abs(y) > 1e6) {
                started = false;
                continue;
            }

            // 检测间断点（如 tan 的渐近线）
            if (prevY !== null && Math.abs(y - prevY) > (yRange[1] - yRange[0]) * 2) {
                started = false;
            }

            const px = this._xToPixel(x, w, xRange);
            const py = this._yToPixel(y, h, yRange);

            if (!started) {
                ctx.moveTo(px, py);
                started = true;
            } else {
                ctx.lineTo(px, py);
            }
            prevY = y;
        }
        ctx.stroke();

        // 函数标签
        const labelX = xRange[1] - (xRange[1] - xRange[0]) * 0.05;
        let labelY;
        try { labelY = fn(labelX); } catch { labelY = yRange[1]; }
        if (isFinite(labelY) && labelY >= yRange[0] && labelY <= yRange[1]) {
            const px = this._xToPixel(labelX, w, xRange);
            const py = this._yToPixel(labelY, h, yRange);
            ctx.fillStyle = color;
            ctx.font = 'bold 12px sans-serif';
            ctx.textAlign = 'right';
            const cleanLabel = exprStr.replace(/^[fg]\(x\)\s*=\s*/, '');
            ctx.fillText(cleanLabel, px - 4, py - 8);
        }
    },

    // ==================== 关键点绘制 ====================
    _drawPoints(ctx, w, h, xRange, yRange, points) {
        points.forEach((pt, i) => {
            this._drawSinglePoint(ctx, w, h, xRange, yRange, pt, i);
        });
    },

    _drawSinglePoint(ctx, w, h, xRange, yRange, pt, idx) {
        const [x, y, label] = pt;
        const px = this._xToPixel(x, w, xRange);
        const py = this._yToPixel(y, h, yRange);
        const color = this.COLORS.curve[(idx + 1) % this.COLORS.curve.length];

        // 外圈
        ctx.beginPath();
        ctx.arc(px, py, 6, 0, Math.PI * 2);
        ctx.fillStyle = this.COLORS.pointFill;
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.stroke();

        // 内点
        ctx.beginPath();
        ctx.arc(px, py, 2.5, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();

        // 标签
        const text = label || `(${x}, ${y})`;
        ctx.fillStyle = this.COLORS.label;
        ctx.font = 'bold 11px sans-serif';
        ctx.textAlign = 'center';

        // 根据位置决定标签方向
        const offsetY = py > 40 ? -14 : 18;
        ctx.fillText(text, px, py + offsetY);
    },

    // ==================== 图形说明 ====================
    _drawDescription(ctx, w, desc) {
        ctx.fillStyle = 'rgba(255,255,255,0.85)';
        ctx.fillRect(8, 4, ctx.measureText(desc).width + 20, 22);
        ctx.fillStyle = this.COLORS.label;
        ctx.font = '12px sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText(desc, 18, 20);
    },

    // ==================== 表达式解析 ====================
    _parseExpression(exprStr) {
        if (!exprStr) return null;
        // 清理：f(x)=... 或 g(x)=... 或 y=...
        let body = exprStr
            .replace(/^[fgh]\(x\)\s*=\s*/i, '')
            .replace(/^y\s*=\s*/i, '')
            .trim();

        // 替换数学函数为 JS Math
        body = body
            .replace(/\bsqrt\s*\(/g, 'Math.sqrt(')
            .replace(/\babs\s*\(/g, 'Math.abs(')
            .replace(/\bsin\s*\(/g, 'Math.sin(')
            .replace(/\bcos\s*\(/g, 'Math.cos(')
            .replace(/\btan\s*\(/g, 'Math.tan(')
            .replace(/\blog\s*\(/g, 'Math.log(')
            .replace(/\bln\s*\(/g, 'Math.log(')
            .replace(/\bexp\s*\(/g, 'Math.exp(')
            .replace(/\bpi\b/gi, 'Math.PI')
            .replace(/\be\b(?![a-z])/g, 'Math.E')
            .replace(/\^/g, '**');  // 幂运算

        // 尝试编译为函数
        try {
            // 安全检查：只允许数学表达式
            if (/[;=]/.test(body) || /\bfunction\b/.test(body) || /\breturn\b/.test(body)) {
                return null;
            }
            return new Function('x', `"use strict"; return (${body});`);
        } catch {
            return null;
        }
    },

    // ==================== 坐标转换 ====================
    _xToPixel(x, w, xRange) {
        const [xMin, xMax] = xRange;
        const padding = 40;
        return padding + (x - xMin) / (xMax - xMin) * (w - padding * 2);
    },

    _yToPixel(y, h, yRange) {
        const [yMin, yMax] = yRange;
        const padding = 30;
        return h - padding - (y - yMin) / (yMax - yMin) * (h - padding * 2);
    },

    _sleep(ms) {
        return new Promise(r => setTimeout(r, ms));
    },
};

// ==================== Math 文本渲染（Unicode） ====================
const MathRenderer = {
    SUPER: { '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹', '+': '⁺', '-': '⁻', '(': '⁽', ')': '⁾', 'n': 'ⁿ' },
    SUB:   { '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉' },

    /**
     * 将 LaTeX 数学文本转为 Unicode 显示
     * @param {string} text - 含 LaTeX 公式的文本
     * @returns {string} Unicode 渲染后的文本
     */
    render(text) {
        if (!text) return '';
        let s = text;

        // 块级公式 $$...$$ → 渲染
        s = s.replace(/\$\$(.*?)\$\$/g, (_, m) => '\n' + this._convert(m) + '\n');
        // 行内公式 $...$ → 渲染
        s = s.replace(/\$(.*?)\$/g, (_, m) => this._convert(m));

        return s;
    },

    _convert(latex) {
        let s = latex.trim();

        // 常见 LaTeX 命令 → Unicode
        s = s
            .replace(/\\sqrt\{([^}]+)\}/g, (_, a) => `√(${a})`)
            .replace(/\\sqrt\[(\d+)\]\{([^}]+)\}/g, (_, n, a) => `${n}√(${a})`)
            .replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1)/($2)')
            .replace(/\\leq/g, '≤').replace(/\\geq/g, '≥')
            .replace(/\\neq/g, '≠').replace(/\\approx/g, '≈')
            .replace(/\\pm/g, '±').replace(/\\mp/g, '∓')
            .replace(/\\times/g, '×').replace(/\\cdot/g, '·')
            .replace(/\\div/g, '÷')
            .replace(/\\infty/g, '∞')
            .replace(/\\pi/g, 'π').replace(/\\alpha/g, 'α')
            .replace(/\\beta/g, 'β').replace(/\\gamma/g, 'γ')
            .replace(/\\theta/g, 'θ').replace(/\\delta/g, 'δ')
            .replace(/\\Delta/g, 'Δ').replace(/\\sum/g, '∑')
            .replace(/\\int/g, '∫').replace(/\\partial/g, '∂')
            .replace(/\\in/g, '∈').replace(/\\notin/g, '∉')
            .replace(/\\subset/g, '⊂').replace(/\\cup/g, '∪')
            .replace(/\\cap/g, '∩').replace(/\\forall/g, '∀')
            .replace(/\\exists/g, '∃')
            .replace(/\\sin/g, 'sin').replace(/\\cos/g, 'cos')
            .replace(/\\tan/g, 'tan').replace(/\\log/g, 'log')
            .replace(/\\ln/g, 'ln').replace(/\\lim/g, 'lim');

        // 上标 ^{...} 或 ^x
        s = s.replace(/\^\{([^}]+)\}/g, (_, exp) => this._toSuperscript(exp));
        s = s.replace(/\^(\w)/g, (_, c) => this._toSuperscript(c));

        // 下标 _{...} 或 _x
        s = s.replace(/_\{([^}]+)\}/g, (_, sub) => this._toSubscript(sub));
        s = s.replace(/_(\w)/g, (_, c) => this._toSubscript(c));

        // 清理多余反斜杠
        s = s.replace(/\\[a-zA-Z]+/g, '');
        s = s.replace(/[{}]/g, '');
        s = s.replace(/\\\\/g, '\n');

        return s.trim();
    },

    _toSuperscript(s) {
        return [...s].map(c => this.SUPER[c] || c).join('');
    },

    _toSubscript(s) {
        return [...s].map(c => this.SUB[c] || c).join('');
    },
};

// 导出（兼容非模块环境）
if (typeof window !== 'undefined') {
    window.GraphEngine = GraphEngine;
    window.MathRenderer = MathRenderer;
}
