# 📚 错题分析与变式训练智能体 v2.0

理科错题智能分析 · 个性化变式训练 · 学习进度追踪 · 多平台支持

---

## ✨ 功能特点

### 核心功能
- **📷 图片 OCR 识别** — 拍照上传题目，自动识别中英文及数学公式（PaddleOCR / RapidOCR）
- **🤖 智能错题分析** — AI 自动识别知识点、错误类型、难度等级，给出详细解析
- **✏️ 变式训练** — 根据错题自动生成变式题（数值变式/条件变式/逆向变式/综合变式）
- **💡 智能判题** — LLM 判断作答正确性，支持数学等价表达
- **📚 错题锦集** — 浏览所有历史错题，按学科筛选，查看详情，重新生成变式题
- **📈 学习进度** — 错误类型分布、学科分布、正确率趋势可视化
- **📊 数形结合** — 数学/物理题自动绘制函数图像，支持解题动画演示
- **🧮 数学公式渲染** — LaTeX 公式自动渲染为 Unicode 上下标、分数、根号

### 平台支持
- **Windows EXE** — 双击即用，无需 Python 环境
- **Android APK** — 手机安装即用，内嵌服务端
- **源码运行** — `python app.py` 直接启动

---

## 🛠️ 技术架构

```
┌─────────────────────────────────────────┐
│          core/ 业务逻辑层（纯 Python）     │
│  analyzer │ generator │ database │ ocr   │
│  llm_client │ prompts │ config          │
└──────────────────┬──────────────────────┘
                   │
       ┌───────────┴───────────┐
       │   api_server.py       │
       │   FastAPI REST API    │
       └───────────┬───────────┘
                   │
      ┌────────────┼────────────┐
      │                         │
┌─────┴─────┐           ┌──────┴──────┐
│  EXE 桌面版 │           │  APK 安卓版  │
│  PyWebView  │           │   Kivy      │
│  HTML/CSS/JS│           │  WebView    │
└───────────┘           └─────────────┘
```

| 组件 | 技术 |
|------|------|
| 后端 API | FastAPI + Uvicorn |
| 前端 | HTML + CSS + JavaScript（零框架，零 CDN 依赖） |
| OCR | PaddleOCR / RapidOCR（EXE 端） |
| LLM | OpenAI 兼容接口（统一适配多后端） |
| 存储 | SQLite |
| 桌面封装 | PyWebView + PyInstaller |
| 安卓封装 | Kivy + Buildozer |
| 数学渲染 | 自研 LaTeX → Unicode/HTML 渲染器 |
| 函数绘图 | Canvas API（纯 JS，零依赖） |

---

## 📦 安装运行

### 方式 1：直接运行 EXE（推荐）

```
dist\错题分析智能体\错题分析智能体.exe
```

双击即可，自动打开桌面窗口，无需安装任何依赖。

### 方式 2：安装 APK

将 `erroragent-2.0.0-arm64-v8a-debug.apk` 传到 Android 手机，点击安装即可。

### 方式 3：源码运行

```bash
pip install -r requirements.txt
python main_desktop.py    # 桌面版（PyWebView 窗口）
# 或
python api_server.py      # 仅启动 API，浏览器访问 http://localhost:18760
```

---

## ⚙️ 配置大模型

### 方式 1：界面配置（推荐）

打开应用 → 设置 Tab → 点击预设按钮一键填入：

| 预设 | 模型 | 说明 |
|------|------|------|
| 🟢 小米 MIMO | mimo-v2.5-pro | 国内免费，推荐入门 |
| 🔵 DeepSeek | deepseek-chat | 性价比高 |
| 🟣 OpenAI | gpt-4o | 最强通用 |
| 🟠 Ollama 本地 | qwen2.5:7b | 完全离线，需安装 Ollama |
| 🔴 Claude | claude-3-5-sonnet | Anthropic 出品 |

### 方式 2：编辑 config.yaml

```yaml
llm:
  provider: "deepseek"      # ollama|mimo|deepseek|openai|claude|custom
  model: "deepseek-chat"
  api_key: "your-api-key"
  base_url: "https://api.deepseek.com"
  temperature: 0.3
  max_tokens: 16384

ocr:
  engine: "rapidocr"         # paddleocr|rapidocr
  lang: "ch"
  use_gpu: false
```

---

## 📁 项目结构

```
├── app.py                  # 旧版 Gradio 入口（已废弃）
├── api_server.py           # FastAPI REST API 后端 ⭐
├── main_desktop.py         # 桌面版入口（PyWebView）⭐
├── main_mobile.py          # 安卓版入口（Kivy）⭐
├── main.py                 # Buildozer 入口文件
├── config.py               # 配置管理
├── config.yaml             # 配置文件
├── requirements.txt        # Python 依赖
│
├── core/                   # 业务逻辑层（零 UI 依赖）
│   ├── analyzer.py         # 错题分析引擎
│   ├── generator.py        # 变式题目生成器
│   ├── database.py         # SQLite 存储层
│   ├── llm_client.py       # 统一 LLM 客户端
│   └── ocr_engine.py       # OCR 识别引擎
│
├── prompts/                # LLM Prompt 模板
│   ├── analysis.py         # 分析 Prompt（含 graph 字段）
│   └── generation.py       # 生成 Prompt
│
├── web/                    # 前端资源 ⭐
│   ├── index.html          # 单页应用主页
│   ├── app.css             # 完整样式表（语义化，零依赖）
│   ├── app.js              # 前端逻辑
│   └── graph.js            # Canvas 数学绘图引擎
│
├── utils/
│   ├── image_utils.py      # 图像预处理
│   └── text_utils.py       # 文本清理
│
├── data/
│   ├── errors.db           # SQLite 数据库（自动生成）
│   └── uploads/            # 上传图片
│
├── dist/                   # 打包输出 ⭐
│   ├── 错题分析智能体/       # Windows EXE
│   └── erroragent-*.apk    # Android APK
│
├── build.py                # EXE 打包脚本
├── build_exe.bat           # EXE 一键打包
├── build_apk_wsl.sh        # APK WSL 构建脚本
├── buildozer.spec          # Android 构建配置
└── tests/                  # 测试套件
```

---

## 🔌 API 接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 前端页面 |
| `/api/ocr` | POST | 图片 OCR 识别 |
| `/api/analyze` | POST | 错题分析 |
| `/api/generate` | POST | 生成变式题 |
| `/api/hint` | POST | 获取提示 |
| `/api/judge` | POST | 判定答案 |
| `/api/history` | GET | 学习进度统计 |
| `/api/collection` | GET | 错题锦集列表 |
| `/api/question/{id}` | GET | 单题详情 |
| `/api/regenerate` | POST | 重新生成变式题 |
| `/api/settings` | GET/POST | 读取/保存配置 |
| `/api/test-llm` | GET | 测试 LLM 连接 |
| `/api/export` | GET | 导出题库 |
| `/api/clear` | POST | 清空数据 |

---

## 📖 使用流程

1. **录入错题** → 上传图片 OCR 识别 或 手动输入题目
2. **查看分析** → AI 自动分析知识点、错误原因、正确解法，数学题自动绘图
3. **变式训练** → 生成变式题，作答后 AI 智能判题
4. **错题锦集** → 浏览所有历史错题，按学科筛选，重新生成变式题
5. **查看进度** → 统计错误类型、学科分布、正确率趋势

---

## 📝 License

MIT
