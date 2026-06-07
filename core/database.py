"""
SQLite 存储层 — 错题、分析、变式、作答记录
"""
import json
import sqlite3
from pathlib import Path
from datetime import datetime


class ErrorDatabase:
    def __init__(self, db_path: str = "data/errors.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_tables()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_tables(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_text TEXT NOT NULL,
                    subject TEXT,
                    image_path TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER REFERENCES questions(id),
                    knowledge_points TEXT,
                    error_type TEXT,
                    difficulty INTEGER,
                    correct_solution TEXT,
                    error_analysis TEXT,
                    key_concepts TEXT,
                    suggested_review TEXT,
                    raw_llm_response TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS variants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER REFERENCES questions(id),
                    question_text TEXT NOT NULL,
                    variant_type TEXT,
                    difficulty INTEGER,
                    solution_steps TEXT,
                    answer TEXT,
                    hint TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    variant_id INTEGER REFERENCES variants(id),
                    student_answer TEXT,
                    is_correct BOOLEAN,
                    feedback TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

    # ==================== 题目 ====================

    def add_question(self, question_text: str, subject: str = None, image_path: str = None) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO questions (question_text, subject, image_path) VALUES (?, ?, ?)",
                (question_text, subject, image_path),
            )
            return cur.lastrowid

    def get_question(self, question_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
            return dict(row) if row else None

    def list_questions(self, subject: str = None, limit: int = 50) -> list[dict]:
        with self._conn() as conn:
            if subject:
                rows = conn.execute(
                    "SELECT * FROM questions WHERE subject = ? ORDER BY created_at DESC LIMIT ?",
                    (subject, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM questions ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    # ==================== 分析 ====================

    def save_analysis(self, question_id: int, analysis: dict) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO analyses
                   (question_id, knowledge_points, error_type, difficulty,
                    correct_solution, error_analysis, key_concepts, suggested_review, raw_llm_response)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    question_id,
                    json.dumps(analysis.get("knowledge_points", []), ensure_ascii=False),
                    analysis.get("error_type"),
                    analysis.get("difficulty"),
                    analysis.get("correct_solution"),
                    analysis.get("error_analysis"),
                    analysis.get("key_concepts"),
                    analysis.get("suggested_review"),
                    analysis.get("raw_llm_response"),
                ),
            )
            return cur.lastrowid

    def get_analysis(self, question_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM analyses WHERE question_id = ? ORDER BY created_at DESC LIMIT 1",
                (question_id,),
            ).fetchone()
            if row:
                d = dict(row)
                d["knowledge_points"] = json.loads(d.get("knowledge_points") or "[]")
                return d
            return None

    # ==================== 变式 ====================

    def save_variant(self, question_id: int, variant: dict) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO variants
                   (question_id, question_text, variant_type, difficulty, solution_steps, answer, hint)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    question_id,
                    variant["question_text"],
                    variant.get("variant_type"),
                    variant.get("difficulty"),
                    json.dumps(variant.get("solution_steps", []), ensure_ascii=False),
                    variant.get("answer"),
                    variant.get("hint"),
                ),
            )
            return cur.lastrowid

    def get_variants(self, question_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM variants WHERE question_id = ? ORDER BY id", (question_id,)
            ).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["solution_steps"] = json.loads(d.get("solution_steps") or "[]")
                result.append(d)
            return result

    # ==================== 作答 ====================

    def record_attempt(self, variant_id: int, student_answer: str, is_correct: bool, feedback: str = "") -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO attempts (variant_id, student_answer, is_correct, feedback) VALUES (?, ?, ?, ?)",
                (variant_id, student_answer, is_correct, feedback),
            )
            return cur.lastrowid

    # ==================== 统计 ====================

    def get_progress(self) -> dict:
        """返回学习进度概览"""
        with self._conn() as conn:
            total_questions = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            total_variants = conn.execute("SELECT COUNT(*) FROM variants").fetchone()[0]
            total_attempts = conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            correct_attempts = conn.execute("SELECT COUNT(*) FROM attempts WHERE is_correct = 1").fetchone()[0]
            accuracy = (correct_attempts / total_attempts * 100) if total_attempts > 0 else 0

            return {
                "total_questions": total_questions,
                "total_variants": total_variants,
                "total_attempts": total_attempts,
                "correct_attempts": correct_attempts,
                "accuracy": round(accuracy, 1),
            }

    def get_error_type_stats(self) -> list[dict]:
        """错误类型分布"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT error_type, COUNT(*) as count FROM analyses GROUP BY error_type"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_subject_stats(self) -> list[dict]:
        """学科分布"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT subject, COUNT(*) as count FROM questions GROUP BY subject"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_recent_questions(self, limit: int = 20) -> list[dict]:
        """最近的错题（含分析信息）"""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT q.id, q.question_text, q.subject, q.created_at,
                          a.error_type, a.difficulty, a.knowledge_points
                   FROM questions q
                   LEFT JOIN analyses a ON q.id = a.question_id
                   ORDER BY q.created_at DESC LIMIT ?""",
                (limit,),
            ).fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["knowledge_points"] = json.loads(d.get("knowledge_points") or "[]")
                result.append(d)
            return result
