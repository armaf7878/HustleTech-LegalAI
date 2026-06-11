import json
import re
import sqlite3
from pathlib import Path
from tqdm import tqdm


INPUT_DIRS = [
    Path("../data/Dataset_Hybrid_Clean_Dedup/legal_articles_shards")
]

OUTPUT_DB = Path("../data/Dataset_Hybrid_Clean_Dedup/index/legal_articles_fts.db")
OUTPUT_DB.parent.mkdir(parents=True, exist_ok=True)


def normalize_inline(value):
    if value is None:
        return ""
    value = str(value).replace("\xa0", " ")
    value = re.sub(r"\s+", " ", value).strip()
    return value


def build_search_text(item):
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
        item.get("source_note_text"),
        item.get("content_text"),
    ]

    return " ".join(normalize_inline(x) for x in fields if x)


def iter_jsonl_files(input_dirs):
    for input_dir in input_dirs:
        for file_path in sorted(input_dir.rglob("*.jsonl")):
            yield file_path


def iter_records(input_dirs):
    for file_path in iter_jsonl_files(input_dirs):
        with file_path.open("r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue

                try:
                    yield file_path, line_no, json.loads(line)
                except json.JSONDecodeError:
                    continue


def main():
    if OUTPUT_DB.exists():
        OUTPUT_DB.unlink()

    conn = sqlite3.connect(str(OUTPUT_DB))
    cur = conn.cursor()

    cur.execute("PRAGMA journal_mode = WAL;")
    cur.execute("PRAGMA synchronous = NORMAL;")
    cur.execute("PRAGMA temp_store = MEMORY;")
    cur.execute("PRAGMA cache_size = -200000;")

    cur.execute("""
    CREATE TABLE articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        article_id TEXT,
        relevant_doc TEXT,
        relevant_article TEXT,
        law_id TEXT,
        law_name TEXT,
        doc_type TEXT,
        source_article_no TEXT,
        topic_title TEXT,
        subject_title TEXT,
        chapter_title TEXT,
        heading TEXT,
        content_text TEXT,
        source_url TEXT,
        payload_json TEXT
    );
    """)

    cur.execute("""
    CREATE VIRTUAL TABLE articles_fts USING fts5(
        search_text,
        content='articles',
        content_rowid='id',
        tokenize='unicode61 remove_diacritics 0'
    );
    """)

    batch_articles = []
    batch_fts = []
    batch_size = 2000

    total = 0

    for file_path, line_no, item in tqdm(iter_records(INPUT_DIRS), desc="Build FTS"):
        if not item.get("relevant_article") or not item.get("relevant_doc"):
            continue

        heading = (
            item.get("phapdien_article_heading")
            or item.get("heading")
            or item.get("phapdien_article_title")
        )

        search_text = build_search_text(item)

        batch_articles.append((
            item.get("article_id"),
            item.get("relevant_doc"),
            item.get("relevant_article"),
            item.get("law_id"),
            item.get("law_name"),
            item.get("doc_type"),
            item.get("source_article_no"),
            item.get("topic_title"),
            item.get("subject_title"),
            item.get("chapter_title"),
            heading,
            item.get("content_text"),
            item.get("source_url"),
            json.dumps(item, ensure_ascii=False),
        ))

        batch_fts.append((search_text,))
        total += 1

        if len(batch_articles) >= batch_size:
            cur.executemany("""
            INSERT INTO articles (
                article_id, relevant_doc, relevant_article,
                law_id, law_name, doc_type, source_article_no,
                topic_title, subject_title, chapter_title, heading,
                content_text, source_url, payload_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, batch_articles)

            start_id = cur.lastrowid - len(batch_articles) + 1

            cur.executemany(
                "INSERT INTO articles_fts(rowid, search_text) VALUES (?, ?)",
                [(start_id + i, text[0]) for i, text in enumerate(batch_fts)]
            )

            conn.commit()
            batch_articles.clear()
            batch_fts.clear()

    if batch_articles:
        cur.executemany("""
        INSERT INTO articles (
            article_id, relevant_doc, relevant_article,
            law_id, law_name, doc_type, source_article_no,
            topic_title, subject_title, chapter_title, heading,
            content_text, source_url, payload_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, batch_articles)

        start_id = cur.lastrowid - len(batch_articles) + 1

        cur.executemany(
            "INSERT INTO articles_fts(rowid, search_text) VALUES (?, ?)",
            [(start_id + i, text[0]) for i, text in enumerate(batch_fts)]
        )

        conn.commit()

    cur.execute("INSERT INTO articles_fts(articles_fts) VALUES('optimize');")
    conn.commit()
    conn.close()

    print("DONE")
    print("Total indexed:", total)
    print("Output DB:", OUTPUT_DB)


if __name__ == "__main__":
    main()