"""
Tab 4: 学习进度
展示统计数据、图表、历史记录
"""
import gradio as gr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import rcParams
import numpy as np

# 配置中文字体
def _setup_chinese_font():
    """尝试设置中文字体"""
    candidates = [
        "Microsoft YaHei", "SimHei", "SimSun", "KaiTi",
        "PingFang SC", "Noto Sans CJK SC", "WenQuanYi Micro Hei",
    ]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            rcParams["font.sans-serif"] = [name]
            rcParams["axes.unicode_minus"] = False
            return
    # fallback
    rcParams["axes.unicode_minus"] = False

_setup_chinese_font()


def create_error_type_pie(stats: list) -> plt.Figure:
    """错误类型分布饼图"""
    fig, ax = plt.subplots(figsize=(5, 4))
    if not stats:
        ax.text(0.5, 0.5, "暂无数据", ha="center", va="center", fontsize=14)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        return fig

    labels = [s.get("error_type", "未知") for s in stats]
    values = [s.get("count", 0) for s in stats]
    colors = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]

    ax.pie(values, labels=labels, autopct="%1.0f%%", colors=colors[:len(labels)], startangle=90)
    ax.set_title("错误类型分布", fontsize=14, fontweight="bold")
    return fig


def create_subject_bar(stats: list) -> plt.Figure:
    """学科分布柱状图"""
    fig, ax = plt.subplots(figsize=(5, 4))
    if not stats:
        ax.text(0.5, 0.5, "暂无数据", ha="center", va="center", fontsize=14)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        return fig

    labels = [s.get("subject", "未知") for s in stats]
    values = [s.get("count", 0) for s in stats]
    colors = ["#FF6B6B", "#4ECDC4", "#45B7D1"]

    bars = ax.bar(labels, values, color=colors[:len(labels)])
    ax.set_title("学科错题分布", fontsize=14, fontweight="bold")
    ax.set_ylabel("题目数量")
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                str(int(bar.get_height())), ha="center", va="bottom")
    return fig


def build_history_tab():
    """构建学习进度界面"""
    with gr.Tab("📈 学习进度", id="history"):
        gr.Markdown("## 📈 学习进度总览")

        # 概览数字
        with gr.Row():
            total_q = gr.Number(label="总错题数", value=0, interactive=False)
            total_v = gr.Number(label="变式练习数", value=0, interactive=False)
            total_a = gr.Number(label="作答次数", value=0, interactive=False)
            accuracy = gr.Number(label="正确率 (%)", value=0, interactive=False)

        # 图表
        with gr.Row():
            error_pie = gr.Plot(label="错误类型分布")
            subject_bar = gr.Plot(label="学科分布")

        # 历史记录
        gr.Markdown("### 📋 错题历史记录")
        refresh_btn = gr.Button("🔄 刷新数据", variant="secondary")
        history_table = gr.Dataframe(
            headers=["ID", "题目", "学科", "知识点", "错误类型", "难度", "日期"],
            interactive=False,
            wrap=True,
        )

    return {
        "total_q": total_q,
        "total_v": total_v,
        "total_a": total_a,
        "accuracy": accuracy,
        "error_pie": error_pie,
        "subject_bar": subject_bar,
        "refresh_btn": refresh_btn,
        "history_table": history_table,
    }
