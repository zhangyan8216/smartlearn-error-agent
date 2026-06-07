"""
变式题目生成器
根据错题分析结果生成变式训练题
"""
import json
import re
from dataclasses import dataclass, field
from core.llm_client import LLMClient
from core.analyzer import AnalysisResult
from prompts.generation import build_variant_messages, build_hint_messages, build_judge_messages


@dataclass
class VariantQuestion:
    question_text: str = ""
    difficulty: int = 3
    variant_type: str = ""
    solution_steps: list = field(default_factory=list)
    answer: str = ""
    hint: str = ""


class VariantGenerator:
    def __init__(self, llm_client: LLMClient = None):
        self.llm = llm_client or LLMClient()

    def generate(self, analysis: AnalysisResult, count: int = 3) -> list[VariantQuestion]:
        """根据分析结果生成变式题"""
        messages = build_variant_messages(
            question_text=analysis.original_question,
            error_analysis=analysis.error_analysis,
            knowledge_points=analysis.knowledge_points,
            count=count,
        )
        # 使用流式输出避免超时
        raw = ""
        for chunk in self.llm.chat_stream(messages, temperature=0.7):
            raw += chunk
        return self._parse_variants(raw)

    def generate_hint(self, question_text: str, student_attempt: str = "") -> str:
        """为卡住的学生生成提示"""
        messages = build_hint_messages(question_text, student_attempt)
        raw = ""
        for chunk in self.llm.chat_stream(messages, temperature=0.5):
            raw += chunk
        return raw

    def judge_answer(self, question_text: str, correct_answer: str, student_answer: str) -> dict:
        """判断学生答案是否正确"""
        messages = build_judge_messages(question_text, correct_answer, student_answer)
        raw = ""
        for chunk in self.llm.chat_stream(messages, temperature=0.1):
            raw += chunk
        return self._parse_judge(raw)

    def _parse_variants(self, raw: str) -> list[VariantQuestion]:
        """解析 LLM 返回的变式题"""
        data = self._extract_json(raw)
        variants = []

        if data and "variants" in data:
            for item in data["variants"]:
                v = VariantQuestion(
                    question_text=item.get("question_text", ""),
                    difficulty=item.get("difficulty", 3),
                    variant_type=item.get("variant_type", ""),
                    solution_steps=item.get("solution_steps", []),
                    answer=item.get("answer", ""),
                    hint=item.get("hint", ""),
                )
                if v.question_text:
                    variants.append(v)
        else:
            # 降级：按题目编号分割
            blocks = re.split(r"(?:^|\n)(?:#{1,2}\s*)?(?:变式|题目)[\s\d#：:]+", raw)
            for block in blocks:
                block = block.strip()
                if len(block) > 20:
                    v = VariantQuestion(
                        question_text=block[:500],
                        solution_steps=[block] if len(block) > 50 else [],
                    )
                    variants.append(v)

        return variants

    def _parse_judge(self, raw: str) -> dict:
        """解析判题结果"""
        data = self._extract_json(raw)
        if data:
            return {
                "is_correct": bool(data.get("is_correct", False)),
                "feedback": data.get("feedback", ""),
            }

        # 降级：关键词判断
        is_correct = any(kw in raw for kw in ["正确", "CORRECT", "正确答案", "答案正确"])
        return {"is_correct": is_correct, "feedback": raw[:200]}

    def _extract_json(self, text: str) -> dict | None:
        """从文本中提取 JSON"""
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            pass
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except (json.JSONDecodeError, TypeError):
                pass
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except (json.JSONDecodeError, TypeError):
                pass
        return None

    def to_dict(self, variant: VariantQuestion) -> dict:
        """转为字典"""
        return {
            "question_text": variant.question_text,
            "variant_type": variant.variant_type,
            "difficulty": variant.difficulty,
            "solution_steps": variant.solution_steps,
            "answer": variant.answer,
            "hint": variant.hint,
        }
