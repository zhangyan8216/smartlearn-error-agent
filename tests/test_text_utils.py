"""文本工具测试"""
from utils.text_utils import clean_ocr_text, normalize_math_symbols, merge_multiline_equations


# ==================== clean_ocr_text ====================

def test_clean_empty():
    assert clean_ocr_text("") == ""
    assert clean_ocr_text(None) == ""


def test_clean_whitespace():
    assert clean_ocr_text("  hello   world  ") == "hello world"


def test_clean_multiple_newlines():
    result = clean_ocr_text("a\n\n\n\nb")
    assert result == "a\n\nb"


def test_clean_circled_numbers():
    result = clean_ocr_text("①第一题 ②第二题")
    assert "1.第一题" in result
    assert "2.第二题" in result


def test_clean_math_symbols():
    result = clean_ocr_text("x²+y²")
    assert "^2" in result


# ==================== normalize_math_symbols ====================

def test_normalize_superscript():
    assert normalize_math_symbols("x²") == "x^2"
    assert normalize_math_symbols("x³") == "x^3"


def test_normalize_operators():
    assert normalize_math_symbols("√4") == "\\sqrt4"
    assert normalize_math_symbols("a≤b") == "a\\leqb"
    assert normalize_math_symbols("a≥b") == "a\\geqb"
    assert normalize_math_symbols("a≠b") == "a\\neqb"


def test_normalize_greek():
    assert normalize_math_symbols("α+β=γ") == "\\alpha+\\beta=\\gamma"
    assert normalize_math_symbols("π") == "\\pi"
    assert normalize_math_symbols("θ") == "\\theta"


def test_normalize_calculus():
    assert normalize_math_symbols("∑") == "\\sum"
    assert normalize_math_symbols("∫") == "\\int"
    assert normalize_math_symbols("∞") == "\\infty"


def test_normalize_no_change():
    assert normalize_math_symbols("hello") == "hello"
    assert normalize_math_symbols("123") == "123"


# ==================== merge_multiline_equations ====================

def test_merge_unfinished_lines():
    text = "已知 x+y=5\n求 x 的值"
    result = merge_multiline_equations(text)
    assert "已知 x+y=5 求 x 的值" in result


def test_merge_finished_lines_stay_separate():
    text = "第一题结束。\n第二题开始？"
    result = merge_multiline_equations(text)
    lines = result.split("\n\n")
    assert len(lines) == 2


def test_merge_empty_lines():
    text = "第一段。\n\n第二段。"
    result = merge_multiline_equations(text)
    assert "\n\n" in result


def test_merge_single_line():
    assert merge_multiline_equations("一行文本。") == "一行文本。"


def test_merge_empty():
    assert merge_multiline_equations("") == ""
