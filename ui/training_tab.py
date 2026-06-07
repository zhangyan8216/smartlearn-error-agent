"""
Tab 3: 变式训练
生成变式题、作答、判题、查看提示和解析
"""
import gradio as gr
from ui.analysis_tab import format_difficulty

MAX_VARIANTS = 5


def build_training_tab():
    """构建变式训练界面"""
    with gr.Tab("✏️ 变式训练", id="training"):
        gr.Markdown("## ✏️ 变式训练")

        status_md = gr.Markdown("*请先完成错题分析，然后生成变式题目...*")

        # 变式题容器
        variant_blocks = []
        for i in range(MAX_VARIANTS):
            with gr.Accordion(f"变式题目 {i+1}", open=(i == 0), visible=False) as accordion:
                variant_header = gr.Markdown("")
                variant_question = gr.Markdown("")

                with gr.Row():
                    student_answer = gr.Textbox(
                        label="我的作答",
                        placeholder="在此输入你的解答...",
                        lines=3,
                        scale=3,
                    )

                with gr.Row():
                    submit_btn = gr.Button("✅ 提交答案", variant="primary", size="sm")
                    hint_btn = gr.Button("💡 查看提示", variant="secondary", size="sm")
                    solution_btn = gr.Button("📖 查看解析", variant="secondary", size="sm")

                feedback_display = gr.Markdown("")

                # 提示区域（默认隐藏）
                with gr.Group(visible=False) as hint_group:
                    hint_display = gr.Markdown("")

                # 解析区域（默认隐藏）
                with gr.Group(visible=False) as solution_group:
                    solution_display = gr.Markdown("")

            variant_blocks.append({
                "accordion": accordion,
                "header": variant_header,
                "question": variant_question,
                "answer_input": student_answer,
                "submit_btn": submit_btn,
                "hint_btn": hint_btn,
                "solution_btn": solution_btn,
                "feedback": feedback_display,
                "hint_group": hint_group,
                "hint": hint_display,
                "solution_group": solution_group,
                "solution": solution_display,
            })

    return {
        "status_md": status_md,
        "variant_blocks": variant_blocks,
    }
