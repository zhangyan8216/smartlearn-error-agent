"""分析器纯逻辑测试（不依赖 LLM）"""
import json
import pytest
from core.analyzer import Analyzer, AnalysisResult


@pytest.fixture
def analyzer():
    """创建带 mock LLM 的分析器"""
    class FakeLLM:
        def chat_stream(self, messages, **kw):
            yield '{"subject": "数学", "knowledge_points": ["代数"], "error_type": "计算错误", "difficulty": 3, "correct_solution": "x=2", "error_analysis": "符号错误", "key_concepts": "一元一次方程", "suggested_review": "多练习"}'

    return Analyzer(llm_client=FakeLLM())


# ==================== _extract_json ====================

def test_extract_json_direct():
    a = Analyzer()
    data = a._extract_json('{"key": "value"}')
    assert data == {"key": "value"}


def test_extract_json_code_block():
    a = Analyzer()
    text = '以下是结果：\n```json\n{"key": "value"}\n```\n完毕'
    data = a._extract_json(text)
    assert data == {"key": "value"}


def test_extract_json_braces():
    a = Analyzer()
    text = '分析结果如下：\n{"key": "value"}\n请参考'
    data = a._extract_json(text)
    assert data == {"key": "value"}


def test_extract_json_none():
    a = Analyzer()
    assert a._extract_json("没有JSON的内容") is None
    assert a._extract_json("") is None


def test_extract_json_malformed():
    a = Analyzer()
    assert a._extract_json("{broken json") is None


# ==================== _extract_section ====================

def test_extract_section():
    a = Analyzer()
    text = "# 正确解法\n这是一元一次方程\nx=2\n\n# 错误分析\n符号搞反了"
    result = a._extract_section(text, ["正确解法", "正确解答"])
    assert "一元一次方程" in result


def test_extract_section_not_found():
    a = Analyzer()
    assert a._extract_section("普通文本", ["不存在的标题"]) == ""


def test_extract_section_multiple_headers():
    a = Analyzer()
    text = "# 正确解法\n内容A\n## 核心知识点\n内容B"
    result = a._extract_section(text, ["正确解法"])
    assert "内容A" in result


# ==================== _extract_field ====================

def test_extract_field():
    a = Analyzer()
    text = "学科：数学\n错误类型：计算错误"
    assert a._extract_field(text, ["学科"]) == "数学"
    assert a._extract_field(text, ["错误类型"]) == "计算错误"


def test_extract_field_colon_variants():
    a = Analyzer()
    assert a._extract_field("学科: 英语", ["学科"]) == "英语"
    assert a._extract_field("学科：英语", ["学科"]) == "英语"


def test_extract_field_not_found():
    a = Analyzer()
    assert a._extract_field("无相关内容", ["学科"]) == ""


# ==================== _parse_response ====================

def test_parse_response_json():
    a = Analyzer()
    raw = json.dumps({
        "subject": "数学",
        "knowledge_points": ["几何"],
        "error_type": "审题错误",
        "difficulty": 4,
        "correct_solution": "答案是5",
        "error_analysis": "看错了条件",
        "key_concepts": "勾股定理",
        "suggested_review": "仔细审题",
    }, ensure_ascii=False)
    result = a._parse_response(raw)
    assert result.subject == "数学"
    assert result.knowledge_points == ["几何"]
    assert result.error_type == "审题错误"
    assert result.difficulty == 4


def test_parse_response_markdown_fallback():
    a = Analyzer()
    raw = """# 正确解法
使用勾股定理 a²+b²=c²
# 错误分析
审题不仔细，忽略了直角条件
# 核心知识点
勾股定理
# 复习建议
多画图
学科：数学
错误类型：审题错误"""
    result = a._parse_response(raw)
    assert "勾股定理" in result.correct_solution
    assert "审题" in result.error_analysis
    assert result.subject == "数学"
    assert result.error_type == "审题错误"


# ==================== analyze 端到端（fake LLM） ====================

def test_analyze_e2e(analyzer):
    result = analyzer.analyze("1+1=3")
    assert isinstance(result, AnalysisResult)
    assert result.subject == "数学"
    assert result.original_question == "1+1=3"
    assert result.raw_response != ""


# ==================== to_dict ====================

def test_to_dict():
    a = Analyzer()
    r = AnalysisResult(subject="数学", difficulty=3, knowledge_points=["代数"])
    d = a.to_dict(r)
    assert d["subject"] == "数学"
    assert d["knowledge_points"] == ["代数"]
    assert "raw_llm_response" in d
