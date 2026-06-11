import json
import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings


class SQLiteFTSService:
    _instance = None
    _conn = None
    _query_cache: Dict[Tuple[str, int, Optional[str], Optional[str]], List[Dict[str, Any]]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SQLiteFTSService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if SQLiteFTSService._conn is None:
            db_path = Path(settings.LEGAL_ARTICLES_FTS_DB)

            if not db_path.exists():
                raise FileNotFoundError(f"LEGAL_ARTICLES_FTS_DB not found: {db_path.resolve()}")

            conn = sqlite3.connect(
                str(db_path),
                check_same_thread=False,
            )
            conn.row_factory = sqlite3.Row

            conn.execute("PRAGMA query_only = TRUE;")
            conn.execute("PRAGMA temp_store = MEMORY;")
            conn.execute("PRAGMA cache_size = -100000;")

            SQLiteFTSService._conn = conn

    def _basic_tokens(self, text: str) -> List[str]:
        text = (text or "").lower()
        text = text.replace("\n", " ").replace("\t", " ")

        tokens = re.findall(
            r"[a-zA-ZÀ-ỹ0-9]+",
            text,
            flags=re.UNICODE,
        )

        stopwords = {
            "và", "hoặc", "thì", "là", "của", "cho", "các", "những",
            "một", "khi", "nếu", "được", "phải", "cần", "về", "theo",
            "trong", "tại", "từ", "đến", "với", "này", "đó", "như",
            "nào", "gì", "ra", "sao", "để", "bị", "có", "không",
        }

        tokens = [
            t for t in tokens
            if len(t) >= 2 and t not in stopwords
        ]

        return tokens[:24]

    def _make_match_query(self, query: str) -> str:
        tokens = self._basic_tokens(query)

        if not tokens:
            return ""

        # OR giúp tăng recall hơn AND.
        # Dùng quote để tránh lỗi ký tự đặc biệt.
        return " OR ".join(f'"{t}"' for t in tokens)

    def search(
        self,
        query: str,
        limit: int = 50,
        topic_title: Optional[str] = None,
        doc_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        normalized_query = " ".join(query.lower().strip().split())
        cache_key = (normalized_query, limit, topic_title, doc_type)

        if cache_key in SQLiteFTSService._query_cache:
            return SQLiteFTSService._query_cache[cache_key]

        match_query = self._make_match_query(query)

        if not match_query:
            return []

        conn = SQLiteFTSService._conn

        where_filters = ["articles_fts MATCH ?"]
        params: List[Any] = [match_query]

        if topic_title:
            where_filters.append("a.topic_title = ?")
            params.append(topic_title)

        if doc_type:
            where_filters.append("a.doc_type = ?")
            params.append(doc_type)

        params.append(limit)

        sql = f"""
        SELECT
            a.id,
            a.payload_json,
            bm25(articles_fts) AS rank_score
        FROM articles_fts
        JOIN articles a ON a.id = articles_fts.rowid
        WHERE {" AND ".join(where_filters)}
        ORDER BY rank_score ASC
        LIMIT ?
        """

        rows = conn.execute(sql, params).fetchall()

        results = []

        for row in rows:
            payload = json.loads(row["payload_json"])

            # SQLite bm25 càng nhỏ càng tốt, đổi dấu để service giống BM25 cũ: score càng cao càng tốt.
            score = -float(row["rank_score"])

            results.append({
                "id": payload.get("article_id") or payload.get("relevant_article") or str(row["id"]),
                "score": score,
                "payload": payload,
                "source": "fts",
            })

        SQLiteFTSService._query_cache[cache_key] = results

        return results