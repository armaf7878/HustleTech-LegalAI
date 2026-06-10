import hashlib
import json
import sys
from pathlib import Path

from tqdm import tqdm
from qdrant_client.models import PointStruct

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.services.embedding_service import EmbeddingService
from app.services.qdrant_service import QdrantService
from app.core.config import settings


PROCESSED_JSONL = ROOT_DIR / "data" / "processed" / "legal_articles.jsonl"


def stable_point_id(article: dict) -> str:
    raw = "|".join([
        str(article.get("article_id") or ""),
        str(article.get("phapdien_article_anchor") or ""),
        str(article.get("source_url") or ""),
    ])

    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def build_embedding_text(article: dict) -> str:
    parts = []

    if article.get("law_name"):
        parts.append(f"Văn bản: {article['law_name']}")

    if article.get("source_article_no"):
        parts.append(f"Điều: {article['source_article_no']}")

    if article.get("phapdien_article_heading"):
        parts.append(f"Tiêu đề: {article['phapdien_article_heading']}")

    if article.get("topic_title"):
        parts.append(f"Lĩnh vực: {article['topic_title']}")

    if article.get("content_text"):
        parts.append(f"Nội dung: {article['content_text']}")

    return "\n".join(parts)


def should_index(article: dict) -> bool:
    if not article.get("content_text"):
        return False

    if settings.INDEX_ONLY_VALID_ARTICLES:
        if not article.get("relevant_article"):
            return False
        if not article.get("law_id"):
            return False
        if not article.get("law_name"):
            return False
        if not article.get("source_article_no"):
            return False

    return True


def load_articles() -> list[dict]:
    articles = []

    with PROCESSED_JSONL.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            article = json.loads(line)

            if should_index(article):
                articles.append(article)

    return articles


def main():
    if not PROCESSED_JSONL.exists():
        raise FileNotFoundError(
            f"Processed file not found: {PROCESSED_JSONL}. "
            "Run scripts/build_processed_dataset.py first."
        )

    print(f"[INDEX] Loading articles from {PROCESSED_JSONL}")
    articles = load_articles()
    MAX_INDEX_RECORDS = 500
    articles = articles[:MAX_INDEX_RECORDS]
    print(f"[INDEX] Articles to index: {len(articles)}")

    embedding_service = EmbeddingService()
    qdrant_service = QdrantService()

    vector_size = embedding_service.get_dimension()
    print(f"[INDEX] Embedding model: {settings.EMBEDDING_MODEL}")
    print(f"[INDEX] Vector size: {vector_size}")

    print("[INDEX] Recreating Qdrant collection...")
    qdrant_service.recreate_collection(vector_size=vector_size)

    batch_size = settings.EMBEDDING_BATCH_SIZE
    total_points = 0

    for start in tqdm(range(0, len(articles), batch_size), desc="Indexing"):
        batch = articles[start:start + batch_size]
        texts = [build_embedding_text(article) for article in batch]
        vectors = embedding_service.embed_texts(texts)

        points = []

        for article, vector in zip(batch, vectors):
            point_id = stable_point_id(article)

            payload = {
                "article_id": article.get("article_id"),
                "law_id": article.get("law_id"),
                "law_name": article.get("law_name"),
                "doc_type": article.get("doc_type"),
                "source_article_no": article.get("source_article_no"),
                "relevant_doc": article.get("relevant_doc"),
                "relevant_article": article.get("relevant_article"),

                "topic_number": article.get("topic_number"),
                "topic_title": article.get("topic_title"),
                "subject_id": article.get("subject_id"),
                "subject_title": article.get("subject_title"),

                "chapter_title": article.get("chapter_title"),
                "phapdien_article_title": article.get("phapdien_article_title"),
                "phapdien_article_heading": article.get("phapdien_article_heading"),
                "phapdien_article_anchor": article.get("phapdien_article_anchor"),

                "content_text": article.get("content_text"),
                "source_note_text": article.get("source_note_text"),
                "source_links": article.get("source_links"),
                "source_url": article.get("source_url"),

                "issued_date": article.get("issued_date"),
                "effective_date": article.get("effective_date"),
                "parse_status": article.get("parse_status"),
                "parse_warnings": article.get("parse_warnings"),
            }

            points.append(
                PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            )

        qdrant_service.upsert_points(points)
        total_points += len(points)

    count = qdrant_service.count_points()

    print("[INDEX] Done.")
    print(f"[INDEX] Total upserted: {total_points}")
    print(f"[INDEX] Qdrant count: {count}")


if __name__ == "__main__":
    main()