"""
Tab 2: 分析结果
展示错题分析的完整结果
"""
import gradio as gr


def format_difficulty(d: int) -> str:
    """数字转星级"""
    d = max(1, min(5, d or 3))
    return "⭐" * d + "☆" * (5 - d)


def build_analysis_tab():
    """构建分析结果界面"""
    with gr.Tab("📊 分析结果", id="analysis"):
        gr.Markdown("## 📊 错题分析结果")

        # 等待状态提示
        status_markdown = gr.Markdown("*请先在「录入错题」中输入题目并点击分析...*")

        # 题目信息卡片
        info_header = gr.Markdown(visible=False)
        with gr.Group(visible=False) as info_group:
            with gr.Row():
                with gr.Column(scale=1):
                    subject_display = gr.Markdown("**学科:** -")
                    knowledge_display = gr.Markdown("**知识点:** -")
                with gr.Column(scale=1):
                    error_type_display = gr.Markdown("**错误类型:** -")
                    difficulty_display = gr.Markdown("**难度:** -")

        # 错误分析
        error_analysis_display = gr.Markdown(visible=False)

        # 正确解法
        solution_display = gr.Markdown(visible=False)

        # 核心知识点
        concepts_display = gr.Markdown(visible=False)

        # 复习建议
        review_display = gr.Markdown(visible=False)

        # 操作按钮
        with gr.Row(visible=False) as action_row:
            generate_btn = gr.Button("✏️ 生成变式题目", variant="primary")
            save_btn = gr.Button("💾 保存到题库", variant="secondary")

        save_status = gr.Markdown("")

    return {
        "status_markdown": status_markdown,
        "info_header": info_header,
        "info_group": info_group,
        "subject_display": subject_display,
        "knowledge_display": knowledge_display,
        "error_type_display": error_type_display,
        "difficulty_display": difficulty_display,
        "error_analysis_display": error_analysis_display,
        "solution_display": solution_display,
        "concepts_display": concepts_display,
        "review_display": review_display,
        "action_row": action_row,
        "generate_btn": generate_btn,
        "save_btn": save_btn,
        "save_status": save_status,
    }


def update_analysis_display(result: dict) -> dict:
    """根据分析结果更新界面"""
    if not result:
        return {
            "status_markdown": "❌ 分析失败，请重试",
            "info_header": gr.update(visible=False),
            "info_group": gr.update(visible=False),
            "error_analysis_display": gr.update(visible=False),
            "solution_display": gr.update(visible=False),
            "concepts_display": gr.update(visible=False),
            "review_display": gr.update(visible=False),
            "action_row": gr.update(visible=False),
        }

    kp = result.get("knowledge_points", [])
    kp_str = "、".join(kp) if isinstance(kp, list) else str(kp)

    return {
        "status_markdown": gr.update(value=""),
        "info_header": gr.update(value="### 📋 题目信息", visible=True),
        "info_group": gr.update(visible=True),
        "subject_display": gr.update(value=f"**学科:** {result.get('subject', '未知')}"),
        "knowledge_display": gr.update(value=f"**知识点:** {kp_str}"),
        "error_type_display": gr.update(value=f"**错误类型:** {result.get('error_type', '未知')}"),
        "difficulty_display": gr.update(value=f"**难度:** {format_difficulty(result.get('difficulty', 3))}"),
        "error_analysis_display": gr.update(
            value=f"### 🔍 错误分析\n{result.get('error_analysis', '无')}",
            visible=True,
        ),
        "solution_display": gr.update(
            value=f"### ✅ 正确解法\n{result.get('correct_solution', '无')}",
            visible=True,
        ),
        "concepts_display": gr.update(
            value=f"### 💡 核心知识点\n{result.get('key_concepts', '无')}",
            visible=True,
        ),
        "review_display": gr.update(
            value=f"### 📖 复习建议\n{result.get('suggested_review', '无')}",
            visible=True,
        ),
        "action_row": gr.update(visible=True),
    }
