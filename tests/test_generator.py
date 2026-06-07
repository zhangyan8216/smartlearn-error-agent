"""变式生成器纯逻辑测试（不依赖 LLM）"""
import json
import pytest
from core.generator import VariantGenerator, VariantQuestion
from core.analyzer import AnalysisResult


@pytest.fixture
def generator():
    class FakeLLM:
        def chat_stream(self, messages, **kw):
            yield json.dumps({
                "variants": [
                    {
                        "question_text": "变式1：2+2=?",
                        "difficulty": 2,
                        "variant_type": "同构",
                        "solution_steps": ["直接计算"],
                        "answer": "4",
                        "hint": "想想加法",
                    },
                    {
                        "question_text": "变式2：3+3=?",
                        "difficulty": 3,
                        "variant_type": "进阶",
                        "solution_steps": ["直接计算"],
                        "answer": "6",
                    },
                ]
            }, ensure_ascii=False)

    return VariantGenerator(llm_client=FakeLLM())


# ==================== _extract_json ====================

def test_extract_json_direct():
    g = VariantGenerator()
    assert g._extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_code_block():
    g = VariantGenerator()
    text = '```json\n{"a": 1}\n```'
    assert g._extract_json(text) == {"a": 1}


def test_extract_json_none():
    g = VariantGenerator()
    assert g._extract_json("纯文本") is None


# ==================== _parse_variants ====================

def test_parse_variants_json():
    g = VariantGenerator()
    raw = json.dumps({
        "variants": [
            {"question_text": "题1", "difficulty": 2, "answer": "A"},
            {"question_text": "题2", "difficulty": 4, "answer": "B"},
        ]
    }, ensure_ascii=False)
    variants = g._parse_variants(raw)
    assert len(variants) == 2
    assert variants[0].question_text == "题1"
    assert variants[1].difficulty == 4


def test_parse_variants_skip_empty():
    g = VariantGenerator()
    raw = json.dumps({
        "variants": [
            {"question_text": "有效题", "answer": "A"},
            {"question_text": "", "answer": "B"},  # 空文本，应跳过
        ]
    }, ensure_ascii=False)
    variants = g._parse_variants(raw)
    assert len(variants) == 1


def test_parse_variants_markdown_fallback():
    g = VariantGenerator()
    raw = """变式1：
这是第一道变式题的内容，需要足够的文字长度来进行解析处理

变式2：
这是第二道变式题的内容，同样需要足够的文字长度"""
    variants = g._parse_variants(raw)
    # 降级解析至少应能提取部分内容
    assert len(variants) >= 1


def test_parse_variants_empty():
    g = VariantGenerator()
    assert g._parse_variants("") == []


# ==================== _parse_judge ====================

def test_parse_judge_json_correct():
    g = VariantGenerator()
    raw = '{"is_correct": true, "feedback": "完全正确"}'
    result = g._parse_judge(raw)
    assert result["is_correct"] is True
    assert result["feedback"] == "完全正确"


def test_parse_judge_json_incorrect():
    g = VariantGenerator()
    raw = '{"is_correct": false, "feedback": "符号错误"}'
    result = g._parse_judge(raw)
    assert result["is_correct"] is False
    assert result["feedback"] == "符号错误"


def test_parse_judge_keyword_fallback():
    g = VariantGenerator()
    result = g._parse_judge("学生的回答是正确的，答案正确")
    assert result["is_correct"] is True


def test_parse_judge_keyword_incorrect():
    g = VariantGenerator()
    result = g._parse_judge("回答错误，请再试一次")
    assert result["is_correct"] is False


# ==================== generate 端到端（fake LLM） ====================

def test_generate_e2e(generator):
    analysis = AnalysisResult(
        original_question="1+1=3",
        error_analysis="计算错误",
        knowledge_points=["加法"],
    )
    variants = generator.generate(analysis, count=2)
    assert len(variants) == 2
    assert all(isinstance(v, VariantQuestion) for v in variants)
    assert variants[0].answer == "4"


# ==================== to_dict ====================

def test_to_dict():
    g = VariantGenerator()
    v = VariantQuestion(question_text="题", difficulty=3, answer="A")
    d = g.to_dict(v)
    assert d["question_text"] == "题"
    assert d["difficulty"] == 3


# ==================== judge_answer 端到端 ====================

def test_judge_answer_e2e():
    class FakeLLM:
        def chat_stream(self, messages, **kw):
            yield '{"is_correct": true, "feedback": "很好"}'

    g = VariantGenerator(llm_client=FakeLLM())
    result = g.judge_answer("1+1=?", "2", "2")
    assert result["is_correct"] is True
    assert result["feedback"] == "很好"


# ==================== generate_hint 端到端 ====================

def test_generate_hint_e2e():
    class FakeLLM:
        def chat_stream(self, messages, **kw):
            yield "试试从左边开始计算"

    g = VariantGenerator(llm_client=FakeLLM())
    hint = g.generate_hint("1+1=?", "不知道")
    assert "计算" in hint
