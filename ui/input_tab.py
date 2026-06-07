"""
Tab 1: 错题录入
支持图片 OCR 识别和手动文字输入
"""
import gradio as gr
from core.ocr_engine import OCREngine
from utils.image_utils import preprocess_image
from utils.text_utils import clean_ocr_text
import logging

logger = logging.getLogger(__name__)

# 全局 OCR 引擎（懒加载）
_ocr_engine = None


def get_ocr():
    global _ocr_engine
    if _ocr_engine is None:
        _ocr_engine = OCREngine()
    return _ocr_engine


def ocr_recognize(image_path):
    """图片 OCR 识别"""
    if image_path is None:
        return "", "⚠️ 请先上传图片"
    try:
        processed = preprocess_image(image_path)
        result = get_ocr().recognize(processed)
        cleaned = clean_ocr_text(result.raw_text)
        info = f"✅ 识别完成 | 置信度: {result.confidence:.1%} | 识别到 {len(result.blocks)} 个文本块"
        return cleaned, info
    except Exception as e:
        logger.exception("OCR 识别失败")
        return "", f"❌ OCR 识别失败: {e}"


def build_input_tab():
    """构建错题录入界面"""
    with gr.Tab("📝 录入错题", id="input"):
        gr.Markdown("## 📝 录入错题\n选择图片识别或手动输入题目内容")

        with gr.Row():
            # 左栏：图片输入
            with gr.Column(scale=1):
                gr.Markdown("### 📷 图片识别输入")
                image_input = gr.Image(
                    type="filepath",
                    label="上传题目图片",
                    height=250,
                )
                ocr_btn = gr.Button("🔍 识别文字", variant="secondary", size="sm")
                ocr_status = gr.Markdown("*等待上传图片...*")

            # 右栏：手动输入
            with gr.Column(scale=1):
                gr.Markdown("### ⌨️ 手动输入")
                subject_dropdown = gr.Dropdown(
                    choices=["数学", "物理", "化学", "自动识别"],
                    value="自动识别",
                    label="学科",
                )

        # 题目内容（合并区，OCR结果和手动输入都显示在这里）
        question_text = gr.Textbox(
            label="📋 题目内容",
            placeholder="在此输入题目，或通过图片识别后在此修改...",
            lines=8,
            max_lines=20,
        )

        wrong_answer = gr.Textbox(
            label="❌ 学生的错误解答（可选）",
            placeholder="输入你的错误解答，帮助分析更准确...",
            lines=5,
            max_lines=15,
        )

        # 分析按钮
        analyze_btn = gr.Button("🚀 开始分析", variant="primary", size="lg")

        # OCR 事件
        ocr_btn.click(
            fn=ocr_recognize,
            inputs=[image_input],
            outputs=[question_text, ocr_status],
        )

    return {
        "image_input": image_input,
        "question_text": question_text,
        "wrong_answer": wrong_answer,
        "subject_dropdown": subject_dropdown,
        "analyze_btn": analyze_btn,
    }
