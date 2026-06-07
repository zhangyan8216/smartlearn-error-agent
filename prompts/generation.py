"""
变式题目生成 Prompt 模板
"""

VARIANT_SYSTEM_PROMPT = """你是一位出题经验丰富的理科教师，擅长根据一道错题生成变式训练题。

变式类型说明：
- 数值变式：题目结构相同，更换具体数值
- 条件变式：改变题目中的某个条件或约束
- 逆向变式：从结果出发，逆向求解原来的条件
- 综合变式：融合其他知识点，提升难度

请严格按照以下JSON格式输出，不要输出任何其他内容：
{
    "variants": [
        {
            "question_text": "变式题目内容",
            "variant_type": "数值变式/条件变式/逆向变式/综合变式",
            "difficulty": 1到5的整数,
            "solution_steps": ["步骤1", "步骤2", "步骤3"],
            "answer": "最终答案",
            "hint": "给学生的提示（不直接给答案）"
        }
    ]
}

要求：
- 数学公式请使用 LaTeX 格式
- 解题步骤要详细清晰
- 提示要引导思路，不要直接给出答案
- 不同变式题之间类型应尽量不同
- 难度可以适当调整，但不要偏离原题太远
"""

VARIANT_USER_TEMPLATE = """## 原始错题
{question_text}

## 错误分析
{error_analysis}

## 知识点
{knowledge_points}

请生成 {count} 道变式训练题。"""

HINT_SYSTEM_PROMPT = """你是一位耐心的理科辅导老师。学生在做一道变式题时遇到了困难，需要你给出一个提示。
注意：
- 只给提示，不要直接给出完整答案
- 提示应该引导学生思考正确的方向
- 可以指出关键的解题切入点或需要用到的公式/定理
- 用鼓励的语气"""

HINT_USER_TEMPLATE = """## 题目
{question_text}

## 学生的作答（如有）
{student_attempt}

请给出一个提示。"""

JUDGE_SYSTEM_PROMPT = """你是一位严格的阅卷老师。请判断学生的答案是否正确。
注意：
- 数学上等价的表达视为正确（如 1/2 = 0.5, 2x = x+x）
- 化简形式不同但值相同的答案视为正确
- 需要有解题过程或关键步骤才能算完全正确

请严格按以下JSON格式输出：
{
    "is_correct": true或false,
    "feedback": "简短的评判说明"
}"""

JUDGE_USER_TEMPLATE = """## 题目
{question_text}

## 正确答案
{correct_answer}

## 学生的作答
{student_answer}

请判断学生的答案是否正确。"""


def build_variant_messages(
    question_text: str, error_analysis: str, knowledge_points: list, count: int = 3
) -> list[dict]:
    """构建变式生成请求的 messages"""
    kp_str = "、".join(knowledge_points) if isinstance(knowledge_points, list) else str(knowledge_points)
    user_content = VARIANT_USER_TEMPLATE.format(
        question_text=question_text,
        error_analysis=error_analysis,
        knowledge_points=kp_str,
        count=count,
    )
    return [
        {"role": "system", "content": VARIANT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def build_hint_messages(question_text: str, student_attempt: str = "") -> list[dict]:
    """构建提示请求的 messages"""
    user_content = HINT_USER_TEMPLATE.format(
        question_text=question_text,
        student_attempt=student_attempt or "暂无作答",
    )
    return [
        {"role": "system", "content": HINT_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def build_judge_messages(question_text: str, correct_answer: str, student_answer: str) -> list[dict]:
    """构建判题请求的 messages"""
    user_content = JUDGE_USER_TEMPLATE.format(
        question_text=question_text,
        correct_answer=correct_answer,
        student_answer=student_answer,
    )
    return [
        {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
