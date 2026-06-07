"""
错题分析引擎
调用 LLM 对错题进行深度分析
"""
import json
import re
from dataclasses import dataclass, field
from core.llm_client import LLMClient
from prompts.analysis import build_analysis_messages


@dataclass
class AnalysisResult:
    subject: str = ""
    knowledge_points: list = field(default_factory=list)
    error_type: str = ""
    difficulty: int = 3
    original_question: str = ""
    correct_solution: str = ""
    error_analysis: str = ""
    key_concepts: str = ""
    suggested_review: str = ""
    graph: dict = field(default_factory=dict)
    raw_response: str = ""


class Analyzer:
    def __init__(self, llm_client: LLMClient = None):
        self.llm = llm_client or LLMClient()

    def analyze(self, question_text: str, wrong_answer: str = "") -> AnalysisResult:
        """分析一道错题，返回结构化结果"""
        messages = build_analysis_messages(question_text, wrong_answer)
        # 使用流式输出避免超时
        raw = ""
        for chunk in self.llm.chat_stream(messages):
            raw += chunk
        result = self._parse_response(raw)
        result.original_question = question_text
        result.raw_response = raw
        return result

    def _parse_response(self, raw: str) -> AnalysisResult:
        """从 LLM 响应中提取结构化数据"""
        result = AnalysisResult()

        # 尝试提取 JSON
        data = self._extract_json(raw)
        if data:
            result.subject = data.get("subject", "")
            result.knowledge_points = data.get("knowledge_points", [])
            result.error_type = data.get("error_type", "")
            result.difficulty = data.get("difficulty", 3)
            result.correct_solution = data.get("correct_solution", "")
            result.error_analysis = data.get("error_analysis", "")
            result.key_concepts = data.get("key_concepts", "")
            result.suggested_review = data.get("suggested_review", "")
            result.graph = data.get("graph", {})
            return result

        # JSON 解析失败，用正则降级提取
        result.correct_solution = self._extract_section(raw, ["正确解法", "正确解答", "解题过程"])
        result.error_analysis = self._extract_section(raw, ["错误分析", "错因分析", "错误原因"])
        result.key_concepts = self._extract_section(raw, ["核心知识点", "知识点讲解", "知识点"])
        result.suggested_review = self._extract_section(raw, ["复习建议", "建议"])
        result.subject = self._extract_field(raw, ["学科"])
        result.error_type = self._extract_field(raw, ["错误类型"])
        return result

    def _extract_json(self, text: str) -> dict | None:
        """从文本中提取 JSON 对象"""
        # 尝试直接解析
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            pass

        # 尝试提取 ```json ... ``` 块
        match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except (json.JSONDecodeError, TypeError):
                pass

        # 尝试提取 { ... } 块
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except (json.JSONDecodeError, TypeError):
                pass

        return None

    def _extract_section(self, text: str, headers: list[str]) -> str:
        """用正则从 Markdown 中提取某个章节的内容"""
        for header in headers:
            pattern = rf"(?:^|\n)#+\s*{re.escape(header)}.*?\n(.*?)(?=\n#+|\Z)"
            match = re.search(pattern, text, re.DOTALL)
            if match:
                return match.group(1).strip()
        return ""

    def _extract_field(self, text: str, keywords: list[str]) -> str:
        """提取简单字段值"""
        for kw in keywords:
            pattern = rf"{re.escape(kw)}[：:]\s*(.+?)(?:\n|$)"
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return ""

    def to_dict(self, result: AnalysisResult) -> dict:
        """转为字典，方便存入数据库"""
        return {
            "subject": result.subject,
            "knowledge_points": result.knowledge_points,
            "error_type": result.error_type,
            "difficulty": result.difficulty,
            "correct_solution": result.correct_solution,
            "error_analysis": result.error_analysis,
            "key_concepts": result.key_concepts,
            "suggested_review": result.suggested_review,
            "graph": result.graph,
            "raw_llm_response": result.raw_response,
        }
