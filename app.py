"""
错题分析与变式训练智能体 — 启动入口
"""
import sys
import os
import gradio as gr

# 将项目根目录加入 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_interface import create_interface


def main():
    app = create_interface()
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        show_error=True,
        inbrowser=True,
        theme=gr.themes.Soft(primary_hue="blue", secondary_hue="cyan"),
        css=".main-header { text-align: center; padding: 10px; }",
    )


if __name__ == "__main__":
    main()
