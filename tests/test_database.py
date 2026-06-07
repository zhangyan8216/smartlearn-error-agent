"""数据库层测试"""
import gc
import pytest
import tempfile
import os
import time
from core.database import ErrorDatabase


@pytest.fixture
def db():
    """创建临时数据库"""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    database = ErrorDatabase(path)
    yield database
    # 强制释放所有 SQLite 连接，否则 Windows 上无法删除
    gc.collect()
    try:
        os.unlink(path)
    except PermissionError:
        pass


# ==================== 题目 ====================

def test_add_and_get_question(db):
    qid = db.add_question("1+1=?", subject="数学")
    assert qid >= 1
    q = db.get_question(qid)
    assert q["question_text"] == "1+1=?"
    assert q["subject"] == "数学"
    assert q["image_path"] is None


def test_get_question_not_found(db):
    assert db.get_question(9999) is None


def test_list_questions(db):
    db.add_question("题1", subject="数学")
    db.add_question("题2", subject="英语")
    db.add_question("题3", subject="数学")

    all_q = db.list_questions()
    assert len(all_q) == 3

    math_q = db.list_questions(subject="数学")
    assert len(math_q) == 2

    limited = db.list_questions(limit=1)
    assert len(limited) == 1


def test_add_question_with_image(db):
    qid = db.add_question("看图题", image_path="/tmp/img.png")
    q = db.get_question(qid)
    assert q["image_path"] == "/tmp/img.png"


# ==================== 分析 ====================

def test_save_and_get_analysis(db):
    qid = db.add_question("错题")
    aid = db.save_analysis(qid, {
        "knowledge_points": ["代数", "方程"],
        "error_type": "计算错误",
        "difficulty": 4,
        "correct_solution": "x=2",
        "error_analysis": "符号弄错",
    })
    assert aid >= 1

    analysis = db.get_analysis(qid)
    assert analysis["error_type"] == "计算错误"
    assert analysis["difficulty"] == 4
    assert analysis["knowledge_points"] == ["代数", "方程"]


def test_get_analysis_not_found(db):
    assert db.get_analysis(9999) is None


def test_multiple_analyses_returns_latest(db):
    qid = db.add_question("题")
    db.save_analysis(qid, {"error_type": "旧"})
    time.sleep(1.1)  # SQLite CURRENT_TIMESTAMP 精度为秒，需等待以确保不同时间戳
    db.save_analysis(qid, {"error_type": "新"})
    a = db.get_analysis(qid)
    assert a["error_type"] == "新"


# ==================== 变式 ====================

def test_save_and_get_variants(db):
    qid = db.add_question("原题")
    vid1 = db.save_variant(qid, {
        "question_text": "变式1",
        "variant_type": "同构",
        "difficulty": 3,
        "solution_steps": ["步骤1", "步骤2"],
        "answer": "42",
        "hint": "想想",
    })
    vid2 = db.save_variant(qid, {
        "question_text": "变式2",
        "difficulty": 5,
    })

    variants = db.get_variants(qid)
    assert len(variants) == 2
    assert variants[0]["question_text"] == "变式1"
    assert variants[0]["solution_steps"] == ["步骤1", "步骤2"]
    assert variants[1]["question_text"] == "变式2"


def test_get_variants_empty(db):
    assert db.get_variants(9999) == []


# ==================== 作答 ====================

def test_record_attempt(db):
    qid = db.add_question("题")
    vid = db.save_variant(qid, {"question_text": "变式"})
    aid = db.record_attempt(vid, "学生答案", True, "正确")
    assert aid >= 1


# ==================== 统计 ====================

def test_get_progress_empty(db):
    p = db.get_progress()
    assert p["total_questions"] == 0
    assert p["total_attempts"] == 0
    assert p["accuracy"] == 0


def test_get_progress_with_data(db):
    qid = db.add_question("题")
    vid = db.save_variant(qid, {"question_text": "变式"})
    db.record_attempt(vid, "对", True)
    db.record_attempt(vid, "错", False)

    p = db.get_progress()
    assert p["total_questions"] == 1
    assert p["total_attempts"] == 2
    assert p["correct_attempts"] == 1
    assert p["accuracy"] == 50.0


def test_get_error_type_stats(db):
    qid = db.add_question("题")
    db.save_analysis(qid, {"error_type": "计算错误"})
    db.save_analysis(qid, {"error_type": "概念错误"})

    stats = db.get_error_type_stats()
    types = {s["error_type"]: s["count"] for s in stats}
    assert types["计算错误"] == 1
    assert types["概念错误"] == 1


def test_get_subject_stats(db):
    db.add_question("题1", subject="数学")
    db.add_question("题2", subject="数学")
    db.add_question("题3", subject="英语")

    stats = db.get_subject_stats()
    subjects = {s["subject"]: s["count"] for s in stats}
    assert subjects["数学"] == 2
    assert subjects["英语"] == 1


def test_get_recent_questions(db):
    qid = db.add_question("有分析的题", subject="数学")
    db.save_analysis(qid, {"error_type": "计算错误", "difficulty": 3, "knowledge_points": ["代数"]})
    db.add_question("无分析的题")

    recent = db.get_recent_questions()
    assert len(recent) == 2
    # 有分析的那条应该有 error_type
    with_analysis = [r for r in recent if r.get("error_type")]
    assert len(with_analysis) == 1
