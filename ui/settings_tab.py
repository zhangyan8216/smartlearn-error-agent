"""
Tab 5: 设置
模型配置、OCR 设置、数据管理
"""
import gradio as gr


def build_settings_tab():
    """构建设置界面"""
    with gr.Tab("⚙️ 设置", id="settings"):
        gr.Markdown("## ⚙️ 系统设置")

        # ---- LLM 配置 ----
        gr.Markdown("### 🤖 模型配置")

        provider = gr.Dropdown(
            choices=["mimo", "ollama", "deepseek", "openai", "claude", "custom"],
            value="mimo",
            label="LLM 提供方",
        )
        model_name = gr.Textbox(
            value="mimo-v2.5-pro",
            label="模型名称",
            placeholder="如 mimo-v2.5-pro, qwen2.5:7b, deepseek-chat",
        )
        base_url = gr.Textbox(
            value="https://token-plan-cn.xiaomimimo.com/v1",
            label="API 地址",
            placeholder="https://token-plan-cn.xiaomimimo.com/v1",
        )
        api_key = gr.Textbox(
            value="tp-cuixkrjv6maa958yuic98entv75pu19rgz8uutmt3ey1op43",
            label="API 密钥",
            type="password",
            placeholder="输入 API Key",
        )

        with gr.Row():
            test_btn = gr.Button("🔗 测试连接", variant="secondary")
            save_config_btn = gr.Button("💾 保存配置", variant="primary")

        config_status = gr.Markdown("")

        # ---- 提供方切换时自动填充 URL ----
        PROVIDER_URLS = {
            "mimo": "https://token-plan-cn.xiaomimimo.com/v1",
            "ollama": "http://localhost:11434/v1",
            "deepseek": "https://api.deepseek.com",
            "openai": "https://api.openai.com/v1",
            "claude": "https://api.anthropic.com/v1",
            "custom": "",
        }

        def on_provider_change(p):
            return PROVIDER_URLS.get(p, "")

        provider.change(fn=on_provider_change, inputs=[provider], outputs=[base_url])

        # ---- OCR 设置 ----
        gr.Markdown("### 📷 OCR 设置")
        ocr_engine = gr.Dropdown(
            choices=["paddleocr", "rapidocr"],
            value="paddleocr",
            label="OCR 引擎",
        )

        # ---- 数据管理 ----
        gr.Markdown("### 💾 数据管理")
        with gr.Row():
            export_btn = gr.Button("📥 导出题库", variant="secondary")
            clear_btn = gr.Button("🗑️ 清空数据", variant="stop")
        data_status = gr.Markdown("")

    return {
        "provider": provider,
        "model_name": model_name,
        "base_url": base_url,
        "api_key": api_key,
        "test_btn": test_btn,
        "save_config_btn": save_config_btn,
        "config_status": config_status,
        "ocr_engine": ocr_engine,
        "export_btn": export_btn,
        "clear_btn": clear_btn,
        "data_status": data_status,
    }
