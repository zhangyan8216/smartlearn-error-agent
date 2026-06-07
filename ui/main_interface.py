"""
主界面 — 组装所有 Tab，连接事件处理
"""
import gradio as gr
import logging
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import config
from core.database import ErrorDatabase
from core.llm_client import LLMClient
from core.analyzer import Analyzer
from core.generator import VariantGenerator

from ui.input_tab import build_input_tab
from ui.analysis_tab import build_analysis_tab, update_analysis_display, format_difficulty
from ui.training_tab import build_training_tab
from ui.history_tab import build_history_tab
from ui.settings_tab import build_settings_tab

logger = logging.getLogger(__name__)

# 全局实例
db = ErrorDatabase(config.db_path)
llm = LLMClient()
analyzer = Analyzer(llm)
generator = VariantGenerator(llm)

# 会话状态（用 Gradio State 管理）
MAX_VARIANTS = 5


def create_interface():
    """创建 Gradio 主界面"""

    with gr.Blocks(title="错题分析与变式训练智能体") as app:

        # ---- 会话状态 ----
        state_analysis = gr.State(None)      # 当前分析结果 (dict)
        state_variants = gr.State([])        # 当前变式题列表 (list[dict])
        state_question_id = gr.State(None)   # 当前题目 DB ID

        gr.Markdown(
            "# 📚 错题分析与变式训练智能体\n"
            "*理科错题智能分析 · 个性化变式训练 · 学习进度追踪*",
            elem_classes="main-header",
        )

        # 构建各 Tab
        input_comp = build_input_tab()
        analysis_comp = build_analysis_tab()
        training_comp = build_training_tab()
        history_comp = build_history_tab()
        settings_comp = build_settings_tab()

        # ================================================================
        #  分析按钮事件
        # ================================================================
        analysis_output_keys = [
            "status_markdown", "info_header", "info_group",
            "subject_display", "knowledge_display",
            "error_type_display", "difficulty_display",
            "error_analysis_display", "solution_display",
            "concepts_display", "review_display", "action_row",
        ]

        def on_analyze(question_text, wrong_answer, subject):
            print(f"[DEBUG] on_analyze 被调用, question_text={question_text[:50] if question_text else 'None'}")
            if not question_text or not question_text.strip():
                err = {k: gr.update() for k in analysis_output_keys}
                err["status_markdown"] = "⚠️ 请先输入题目内容"
                return [None, None] + [err[k] for k in analysis_output_keys]

            subj = None if subject == "自动识别" else subject
            qid = db.add_question(question_text.strip(), subj)
            print(f"[DEBUG] 题目已保存 ID={qid}")

            try:
                print(f"[DEBUG] 开始调用 analyzer.analyze...")
                result = analyzer.analyze(
                    question_text.strip(),
                    wrong_answer.strip() if wrong_answer else "",
                )
                print(f"[DEBUG] 分析完成")
                result_dict = analyzer.to_dict(result)
                result_dict["original_question"] = question_text.strip()
                db.save_analysis(qid, result_dict)

                updates = update_analysis_display(result_dict)
                print(f"[DEBUG] 返回结果")
                return [result_dict, qid] + [updates[k] for k in analysis_output_keys]
            except Exception as e:
                print(f"[DEBUG] 分析失败: {e}")
                logger.exception(f"分析失败 ID={qid}")
                err = {k: gr.update() for k in analysis_output_keys}
                err["status_markdown"] = f"❌ 分析失败: {str(e)[:200]}"
                return [None, None] + [err[k] for k in analysis_output_keys]

        analyze_outputs = [state_analysis, state_question_id] + [
            analysis_comp[k] for k in analysis_output_keys
        ]

        input_comp["analyze_btn"].click(
            fn=on_analyze,
            inputs=[input_comp["question_text"], input_comp["wrong_answer"], input_comp["subject_dropdown"]],
            outputs=analyze_outputs,
        )

        # ================================================================
        #  生成变式题按钮事件
        # ================================================================
        def on_generate(analysis_dict, qid):
            """生成变式题 → 更新训练 Tab"""
            if not analysis_dict:
                return _variant_updates_empty("⚠️ 请先完成错题分析")

            try:
                # 从 dict 恢复 AnalysisResult 对象
                from core.analyzer import AnalysisResult
                ar = AnalysisResult(
                    subject=analysis_dict.get("subject", ""),
                    knowledge_points=analysis_dict.get("knowledge_points", []),
                    error_type=analysis_dict.get("error_type", ""),
                    difficulty=analysis_dict.get("difficulty", 3),
                    original_question=analysis_dict.get("original_question", ""),
                    error_analysis=analysis_dict.get("error_analysis", ""),
                )
                variants = generator.generate(ar, count=config.variant_count)
                variant_dicts = [generator.to_dict(v) for v in variants]

                # 保存到数据库
                if qid:
                    for vd in variant_dicts:
                        db.save_variant(qid, vd)

                return _variant_updates_fill(variant_dicts)
            except Exception as e:
                logger.exception("生成变式题失败")
                return _variant_updates_empty(f"❌ 生成失败: {e}")

        # 输出列表: state_variants, status_md, 然后每题3个(accordion, header, question)
        variant_outputs = [state_variants, training_comp["status_md"]]
        for block in training_comp["variant_blocks"]:
            variant_outputs.extend([block["accordion"], block["header"], block["question"]])

        analysis_comp["generate_btn"].click(
            fn=on_generate,
            inputs=[state_analysis, state_question_id],
            outputs=variant_outputs,
        )

        # ================================================================
        #  变式题交互事件（提交/提示/解析）
        # ================================================================
        for i, block in enumerate(training_comp["variant_blocks"]):
            # 提交答案
            def _make_submit(idx):
                def on_submit(variants_state, student_answer):
                    if not variants_state or idx >= len(variants_state):
                        return "⚠️ 没有可提交的题目"
                    v = variants_state[idx]
                    try:
                        result = generator.judge_answer(v["question_text"], v["answer"], student_answer)
                        ok = result.get("is_correct", False)
                        fb = result.get("feedback", "")
                        icon = "✅ 回答正确！" if ok else "❌ 回答错误"
                        return f"**{icon}**\n\n{fb}"
                    except Exception as e:
                        return f"⚠️ 判题失败: {e}"
                return on_submit

            block["submit_btn"].click(
                fn=_make_submit(i),
                inputs=[state_variants, block["answer_input"]],
                outputs=[block["feedback"]],
            )

            # 查看提示
            def _make_hint(idx):
                def on_hint(variants_state):
                    if not variants_state or idx >= len(variants_state):
                        return gr.update(visible=False), ""
                    v = variants_state[idx]
                    try:
                        hint = generator.generate_hint(v["question_text"])
                        return gr.update(visible=True), f"### 💡 提示\n{hint}"
                    except Exception as e:
                        return gr.update(visible=True), f"⚠️ 获取提示失败: {e}"
                return on_hint

            block["hint_btn"].click(
                fn=_make_hint(i),
                inputs=[state_variants],
                outputs=[block["hint_group"], block["hint"]],
            )

            # 查看解析
            def _make_solution(idx):
                def on_solution(variants_state):
                    if not variants_state or idx >= len(variants_state):
                        return gr.update(visible=False), ""
                    v = variants_state[idx]
                    steps = "\n".join(f"**{j+1}.** {s}" for j, s in enumerate(v.get("solution_steps", [])))
                    ans = v.get("answer", "")
                    return gr.update(visible=True), f"### 📖 详细解析\n{steps}\n\n**最终答案:** {ans}"
                return on_solution

            block["solution_btn"].click(
                fn=_make_solution(i),
                inputs=[state_variants],
                outputs=[block["solution_group"], block["solution"]],
            )

        # ================================================================
        #  保存按钮
        # ================================================================
        def on_save(qid):
            if qid:
                return "✅ 已保存到题库"
            return "⚠️ 没有可保存的内容"

        analysis_comp["save_btn"].click(
            fn=on_save,
            inputs=[state_question_id],
            outputs=[analysis_comp["save_status"]],
        )

        # ================================================================
        #  设置页面事件
        # ================================================================
        def on_test_connection():
            success, msg = llm.test_connection()
            return f"{'✅' if success else '❌'} {msg}"

        def on_save_config(provider, model, url, key):
            llm_cfg = {
                "provider": provider, "model": model,
                "base_url": url, "api_key": key,
                "temperature": 0.3, "max_tokens": 4096,
            }
            config.set("llm", llm_cfg)
            config.save()
            llm.reconfigure(llm_cfg)
            return "✅ 配置已保存并生效"

        settings_comp["test_btn"].click(
            fn=on_test_connection,
            outputs=[settings_comp["config_status"]],
        )
        settings_comp["save_config_btn"].click(
            fn=on_save_config,
            inputs=[settings_comp["provider"], settings_comp["model_name"],
                    settings_comp["base_url"], settings_comp["api_key"]],
            outputs=[settings_comp["config_status"]],
        )

        # ================================================================
        #  学习进度刷新
        # ================================================================
        def on_refresh():
            prog = db.get_progress()
            err_stats = db.get_error_type_stats()
            subj_stats = db.get_subject_stats()
            recent = db.get_recent_questions()

            pie = _create_pie(err_stats)
            bar = _create_bar(subj_stats)

            rows = []
            for q in recent:
                kp = q.get("knowledge_points", [])
                kp_str = "、".join(kp) if isinstance(kp, list) else str(kp)
                d = q.get("difficulty") or 3
                rows.append([
                    q.get("id"),
                    (q.get("question_text") or "")[:80],
                    q.get("subject") or "",
                    kp_str[:40],
                    q.get("error_type") or "",
                    "⭐" * d,
                    str(q.get("created_at") or "")[:10],
                ])

            return [prog["total_questions"], prog["total_variants"],
                    prog["total_attempts"], prog["accuracy"],
                    pie, bar, rows]

        history_comp["refresh_btn"].click(
            fn=on_refresh,
            outputs=[history_comp["total_q"], history_comp["total_v"],
                     history_comp["total_a"], history_comp["accuracy"],
                     history_comp["error_pie"], history_comp["subject_bar"],
                     history_comp["history_table"]],
        )

    return app


# ================================================================
#  辅助函数
# ================================================================

def _variant_updates_fill(variant_dicts: list) -> list:
    """生成变式题的界面更新列表"""
    count = len(variant_dicts)
    status = f"✅ 已生成 **{count}** 道变式题目，请逐一作答"
    updates = [variant_dicts, status]  # state_variants, status_md

    for i in range(MAX_VARIANTS):
        if i < count:
            v = variant_dicts[i]
            vt = v.get("variant_type", "")
            diff = format_difficulty(v.get("difficulty", 3))
            header = f"**变式题目 {i+1}** | 类型: {vt} | 难度: {diff}"
            updates.extend([
                gr.update(visible=True, open=(i == 0)),  # accordion
                header,                                   # header
                v.get("question_text", ""),              # question
            ])
        else:
            updates.extend([gr.update(visible=False), "", ""])

    return updates


def _variant_updates_empty(msg: str) -> list:
    """清空变式题界面"""
    updates = [[], msg]  # empty state, status message
    for _ in range(MAX_VARIANTS):
        updates.extend([gr.update(visible=False), "", ""])
    return updates


def _create_pie(stats):
    fig, ax = plt.subplots(figsize=(4, 3))
    if not stats:
        ax.text(0.5, 0.5, "暂无数据", ha="center", va="center", fontsize=14)
        ax.axis("off")
        return fig
    labels = [s["error_type"] or "未知" for s in stats]
    values = [s["count"] for s in stats]
    colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]
    ax.pie(values, labels=labels, autopct="%1.0f%%", colors=colors[:len(labels)], startangle=90)
    ax.set_title("错误类型分布", fontsize=13, fontweight="bold")
    plt.tight_layout()
    return fig


def _create_bar(stats):
    fig, ax = plt.subplots(figsize=(4, 3))
    if not stats:
        ax.text(0.5, 0.5, "暂无数据", ha="center", va="center", fontsize=14)
        ax.axis("off")
        return fig
    labels = [s["subject"] or "未知" for s in stats]
    values = [s["count"] for s in stats]
    colors = ["#FF6B6B", "#4ECDC4", "#45B7D1"]
    bars = ax.bar(labels, values, color=colors[:len(labels)])
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(int(bar.get_height())), ha="center", va="bottom", fontweight="bold")
    ax.set_title("学科分布", fontsize=13, fontweight="bold")
    ax.set_ylabel("题目数量")
    plt.tight_layout()
    return fig
