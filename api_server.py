"""
FastAPI REST API 后端
封装 core/ 层为 HTTP 接口，供桌面端 (PyWebView) 和移动端 (Kivy) 调用
"""
import os
import sys
import json
import uuid
import shutil
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel

# 确保项目根在 sys.path 中
PROJECT_ROOT = Path(__file__).parent.resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import config, PROVIDER_URLS
from core.database import ErrorDatabase
from core.llm_client import LLMClient
from core.analyzer import Analyzer
from core.generator import VariantGenerator
from core.ocr_engine import OCREngine
from utils.image_utils import preprocess_image
from utils.text_utils import clean_ocr_text

logger = logging.getLogger(__name__)

# ---------- 全局实例 ----------
_db_path = os.environ.get('DB_PATH', config.db_path)
_upload_dir = os.environ.get('UPLOAD_DIR', config.upload_dir)
db = ErrorDatabase(_db_path)
llm = LLMClient()
analyzer = Analyzer(llm)
generator = VariantGenerator(llm)
ocr_engine: Optional[OCREngine] = None

def get_ocr() -> OCREngine:
    global ocr_engine
    if ocr_engine is None:
        ocr_cfg = config.ocr_config
        ocr_engine = OCREngine(
            lang=ocr_cfg.get("lang", "ch"),
            use_gpu=ocr_cfg.get("use_gpu", False),
        )
    return ocr_engine


# ---------- Pydantic 请求模型 ----------

class AnalyzeRequest(BaseModel):
    question_text: str
    wrong_answer: str = ""
    subject: str = "自动识别"

class GenerateRequest(BaseModel):
    analysis: dict
    question_id: int
    count: int = 3

class HintRequest(BaseModel):
    question_text: str
    student_attempt: str = ""

class JudgeRequest(BaseModel):
    question_text: str
    correct_answer: str
    student_answer: str

class SaveSettingsRequest(BaseModel):
    provider: str
    model: str
    base_url: str
    api_key: str


# ---------- FastAPI 应用 ----------

def create_app() -> FastAPI:
    app = FastAPI(title="错题分析智能体", version="2.0")

    # ---------- CORS（允许本地 WebView 访问） ----------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------- 前端静态文件 ----------
    web_dir = PROJECT_ROOT / "web"
    if web_dir.exists():
        app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")

    @app.get("/", response_class=HTMLResponse)
    async def index():
        index_file = web_dir / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return HTMLResponse("<h1>错题分析智能体 API 已启动</h1><p>前端文件未找到，请创建 web/index.html</p>")

    # ---------- OCR ----------
    @app.post("/api/ocr")
    async def ocr_recognize(file: UploadFile = File(...)):
        # 保存上传文件
        upload_dir = Path(_upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        ext = Path(file.filename or "img.png").suffix or ".png"
        save_path = upload_dir / f"{uuid.uuid4().hex}{ext}"
        with open(save_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        try:
            # 预处理 + OCR
            processed = preprocess_image(str(save_path))
            engine = get_ocr()
            result = engine.recognize(processed)
            cleaned = clean_ocr_text(result.raw_text)
            return {
                "text": cleaned,
                "confidence": result.confidence,
                "backend": engine.backend_name,
                "blocks_count": len(result.blocks),
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"OCR 识别失败: {e}")

    # ---------- 分析 ----------
    @app.post("/api/analyze")
    async def analyze_question(req: AnalyzeRequest):
        if not req.question_text.strip():
            raise HTTPException(status_code=400, detail="题目内容不能为空")
        try:
            result = analyzer.analyze(req.question_text, req.wrong_answer)
            analysis_dict = analyzer.to_dict(result)
            # 保存到数据库
            subject = req.subject if req.subject != "自动识别" else result.subject
            question_id = db.add_question(req.question_text, subject)
            db.save_analysis(question_id, analysis_dict)
            return {
                "question_id": question_id,
                "analysis": analysis_dict,
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"分析失败: {e}")

    # ---------- 生成变式题 ----------
    @app.post("/api/generate")
    async def generate_variants(req: GenerateRequest):
        if not req.analysis:
            raise HTTPException(status_code=400, detail="请先分析题目")
        try:
            from core.analyzer import AnalysisResult
            a = req.analysis
            analysis_result = AnalysisResult(
                subject=a.get("subject", ""),
                knowledge_points=a.get("knowledge_points", []),
                error_type=a.get("error_type", ""),
                difficulty=a.get("difficulty", 3),
                original_question=a.get("original_question", ""),
                correct_solution=a.get("correct_solution", ""),
                error_analysis=a.get("error_analysis", ""),
                key_concepts=a.get("key_concepts", ""),
                suggested_review=a.get("suggested_review", ""),
            )
            variants = generator.generate(analysis_result, count=req.count)
            variant_dicts = []
            for v in variants:
                vd = generator.to_dict(v)
                db.save_variant(req.question_id, vd)
                variant_dicts.append(vd)
            return {"variants": variant_dicts}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"生成失败: {e}")

    # ---------- 提示 ----------
    @app.post("/api/hint")
    async def get_hint(req: HintRequest):
        try:
            hint = generator.generate_hint(req.question_text, req.student_attempt)
            return {"hint": hint}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"生成提示失败: {e}")

    # ---------- 判题 ----------
    @app.post("/api/judge")
    async def judge_answer(req: JudgeRequest):
        try:
            result = generator.judge_answer(req.question_text, req.correct_answer, req.student_answer)
            return result
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"判题失败: {e}")

    # ---------- 学习进度 ----------
    @app.get("/api/history")
    async def get_history():
        return {
            "progress": db.get_progress(),
            "error_types": db.get_error_type_stats(),
            "subjects": db.get_subject_stats(),
            "recent": db.get_recent_questions(20),
        }

    # ---------- 设置 ----------
    @app.get("/api/settings")
    async def get_settings():
        return {
            "llm": config.llm_config,
            "ocr": config.ocr_config,
            "providers": list(PROVIDER_URLS.keys()),
        }

    @app.post("/api/settings")
    async def save_settings(req: SaveSettingsRequest):
        config.set("llm.provider", req.provider)
        config.set("llm.model", req.model)
        config.set("llm.base_url", req.base_url)
        config.set("llm.api_key", req.api_key)
        config.save()
        llm.reconfigure(config.llm_config)
        return {"status": "ok", "message": "配置已保存"}

    # ---------- 测试 LLM 连接 ----------
    @app.get("/api/test-llm")
    async def test_llm():
        import time
        start = time.time()
        ok, msg = llm.test_connection()
        latency = int((time.time() - start) * 1000)
        return {
            "success": ok,
            "message": msg,
            "latency_ms": latency,
            "model": config.get("llm.model", ""),
            "provider": config.get("llm.provider", ""),
        }

    # ---------- 导出题库 ----------
    @app.get("/api/export")
    async def export_data():
        questions = db.list_questions(limit=1000)
        return {"questions": questions, "count": len(questions)}

    # ---------- 清空数据 ----------
    @app.post("/api/clear")
    async def clear_data():
        """清空所有错题数据（保留配置）"""
        import os
        try:
            db_path = config.db_path
            if os.path.exists(db_path):
                os.remove(db_path)
            # 重新初始化数据库
            db.__init__(db_path)
            return {"status": "ok", "message": "数据已清空"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"清空失败: {e}")

    # ---------- 错题锦集 ----------
    @app.get("/api/collection")
    async def get_collection(subject: str = None, limit: int = 100):
        """返回所有错题 + 分析 + 变式题数量"""
        questions = db.list_questions(subject=subject if subject else None, limit=limit)
        result = []
        for q in questions:
            analysis = db.get_analysis(q["id"])
            variants = db.get_variants(q["id"])
            result.append({
                "id": q["id"],
                "question_text": q["question_text"],
                "subject": q.get("subject", ""),
                "created_at": q.get("created_at", ""),
                "analysis": analysis,
                "variant_count": len(variants),
            })
        return {"items": result, "total": len(result)}

    @app.get("/api/question/{question_id}")
    async def get_question_detail(question_id: int):
        """单道错题完整详情（含分析和变式题）"""
        q = db.get_question(question_id)
        if not q:
            raise HTTPException(status_code=404, detail="题目不存在")
        analysis = db.get_analysis(question_id)
        variants = db.get_variants(question_id)
        return {
            "question": q,
            "analysis": analysis,
            "variants": variants,
        }

    @app.post("/api/regenerate")
    async def regenerate_variants(question_id: int):
        """为已有错题重新生成变式题"""
        q = db.get_question(question_id)
        if not q:
            raise HTTPException(status_code=404, detail="题目不存在")
        analysis = db.get_analysis(question_id)
        if not analysis:
            raise HTTPException(status_code=400, detail="该题无分析记录")
        try:
            from core.analyzer import AnalysisResult
            a = analysis
            analysis_result = AnalysisResult(
                subject=a.get("subject", ""),
                knowledge_points=a.get("knowledge_points", []),
                error_type=a.get("error_type", ""),
                difficulty=a.get("difficulty", 3),
                original_question=q["question_text"],
                correct_solution=a.get("correct_solution", ""),
                error_analysis=a.get("error_analysis", ""),
                key_concepts=a.get("key_concepts", ""),
                suggested_review=a.get("suggested_review", ""),
            )
            variants = generator.generate(analysis_result, count=config.variant_count)
            variant_dicts = []
            for v in variants:
                vd = generator.to_dict(v)
                db.save_variant(question_id, vd)
                variant_dicts.append(vd)
            return {"variants": variant_dicts}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"生成失败: {e}")

    return app


# 直接运行（开发调试用）
if __name__ == "__main__":
    import uvicorn
    app = create_app()
    uvicorn.run(app, host="127.0.0.1", port=18760)
