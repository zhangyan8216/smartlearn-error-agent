"""
文本清理工具
清理 OCR 识别结果、规范化数学符号
"""
import re


def clean_ocr_text(text: str) -> str:
    """清理 OCR 识别的文本"""
    if not text:
        return ""

    # 1) 去除多余空白
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 2) 常见 OCR 错误纠正
    replacements = {
        "①": "1.",
        "②": "2.",
        "③": "3.",
        "④": "4.",
        "⑤": "5.",
        "⑥": "6.",
        "⑦": "7.",
        "⑧": "8.",
        "⑨": "9.",
        "⑩": "10.",
        "，解": "，解",  # 保持
        "×": "×",
        "÷": "÷",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    # 3) 规范化数学符号到 LaTeX 风格
    text = normalize_math_symbols(text)

    return text.strip()


def normalize_math_symbols(text: str) -> str:
    """规范化数学符号"""
    # 常见符号替换
    symbol_map = {
        "²": "^2",
        "³": "^3",
        "√": "\\sqrt",
        "≤": "\\leq",
        "≥": "\\geq",
        "≠": "\\neq",
        "∈": "\\in",
        "∞": "\\infty",
        "π": "\\pi",
        "α": "\\alpha",
        "β": "\\beta",
        "γ": "\\gamma",
        "θ": "\\theta",
        "Δ": "\\Delta",
        "∑": "\\sum",
        "∫": "\\int",
    }
    for sym, latex in symbol_map.items():
        text = text.replace(sym, latex)

    return text


def merge_multiline_equations(text: str) -> str:
    """尝试将多行文本合并为完整题目"""
    lines = text.strip().split("\n")
    merged = []
    buffer = ""

    for line in lines:
        line = line.strip()
        if not line:
            if buffer:
                merged.append(buffer)
                buffer = ""
            continue

        # 如果上一行没结束（没有句号、问号等），合并
        if buffer and not re.search(r"[。？！.?!）)]$", buffer):
            buffer += " " + line
        else:
            if buffer:
                merged.append(buffer)
            buffer = line

    if buffer:
        merged.append(buffer)

    return "\n\n".join(merged)
