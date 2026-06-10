import json
import re
import heapq
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from rank_bm25 import BM25Okapi

from app.core.config import settings


class BM25Service:
    _instance = None
    _is_loaded = False

    _documents: List[Dict[str, Any]] = []
    _tokenized_corpus: List[List[str]] = []
    _bm25: Optional[BM25Okapi] = None

    # Cache kết quả query để khi evaluation/generate lặp lại câu hỏi không tính lại.
    _query_cache: Dict[Tuple[str, int, Optional[str], Optional[str]], List[Dict[str, Any]]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BM25Service, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not BM25Service._is_loaded:
            self._load_corpus()
            BM25Service._is_loaded = True

    def _load_corpus(self) -> None:
        jsonl_path = Path(settings.LEGAL_ARTICLES_JSONL)

        if not jsonl_path.exists():
            raise FileNotFoundError(
                f"LEGAL_ARTICLES_JSONL not found: {jsonl_path.resolve()}"
            )

        documents: List[Dict[str, Any]] = []
        tokenized_corpus: List[List[str]] = []

        with jsonl_path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue

                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    print(f"[BM25] Skip invalid JSON line {line_no}")
                    continue

                if not item.get("relevant_article") or not item.get("relevant_doc"):
                    continue

                search_text = self._build_search_text(item)
                tokens = self._tokenize_document(search_text)

                if not tokens:
                    continue

                documents.append(item)
                tokenized_corpus.append(tokens)

        if not documents:
            raise RuntimeError("BM25 corpus is empty. Check legal_articles.jsonl")

        BM25Service._documents = documents
        BM25Service._tokenized_corpus = tokenized_corpus
        BM25Service._bm25 = BM25Okapi(tokenized_corpus)

        print(f"[BM25] Loaded {len(documents)} documents")

    def _build_search_text(self, item: Dict[str, Any]) -> str:
        fields = [
            item.get("law_id"),
            item.get("law_name"),
            item.get("doc_type"),
            item.get("source_article_no"),
            item.get("phapdien_article_title"),
            item.get("phapdien_article_heading"),
            item.get("topic_title"),
            item.get("subject_title"),
            item.get("chapter_title"),
            item.get("content_text"),
            item.get("source_note_text"),
        ]

        return " ".join(str(x) for x in fields if x)

    def _basic_tokens(self, text: str) -> List[str]:
        if not text:
            return []

        text = text.lower().replace("\n", " ").replace("\t", " ")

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

        return [
            t for t in tokens
            if len(t) >= 2 and t not in stopwords
        ]

    def _add_bigrams(self, tokens: List[str]) -> List[str]:
        if len(tokens) < 2:
            return tokens

        bigrams = [
            tokens[i] + "_" + tokens[i + 1]
            for i in range(len(tokens) - 1)
        ]

        return tokens + bigrams

    def _tokenize_document(self, text: str) -> List[str]:
        """
        Document vẫn giữ bigram để duy trì quality.
        """
        tokens = self._basic_tokens(text)
        return self._add_bigrams(tokens)

    def _tokenize_query(self, text: str) -> List[str]:
        """
        Query cũng giữ bigram nhưng giới hạn token để tránh query quá rộng/quá nặng.
        """
        tokens = self._basic_tokens(text)

        # Giới hạn query token. Câu BTC có thể dài, nếu lấy hết token thì rất chậm và nhiễu.
        tokens = tokens[:28]

        return self._add_bigrams(tokens)

    def search(
        self,
        query: str,
        limit: int = 20,
        topic_title: Optional[str] = None,
        doc_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if BM25Service._bm25 is None:
            raise RuntimeError("BM25 index is not loaded")

        normalized_query = " ".join(query.lower().strip().split())
        cache_key = (normalized_query, limit, topic_title, doc_type)

        if cache_key in BM25Service._query_cache:
            return BM25Service._query_cache[cache_key]

        query_tokens = self._tokenize_query(query)

        if not query_tokens:
            return []

        scores = BM25Service._bm25.get_scores(query_tokens)

        # Dùng heap dạng min-heap để chỉ giữ top limit, không sort toàn bộ candidates.
        heap: List[Tuple[float, int]] = []

        for idx, score in enumerate(scores):
            score = float(score)

            if score <= 0:
                continue

            payload = BM25Service._documents[idx]

            if topic_title and payload.get("topic_title") != topic_title:
                continue

            if doc_type and payload.get("doc_type") != doc_type:
                continue

            if len(heap) < limit:
                heapq.heappush(heap, (score, idx))
            else:
                if score > heap[0][0]:
                    heapq.heapreplace(heap, (score, idx))

        top_items = sorted(heap, key=lambda x: x[0], reverse=True)

        results: List[Dict[str, Any]] = []

        for score, idx in top_items:
            payload = BM25Service._documents[idx]

            results.append({
                "id": payload.get("article_id") or payload.get("relevant_article") or str(idx),
                "score": float(score),
                "payload": payload,
                "source": "bm25",
            })

        BM25Service._query_cache[cache_key] = results

        return results