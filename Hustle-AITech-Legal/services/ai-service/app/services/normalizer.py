import re
from app.schemas.legal_article import NormalizedLegalArticle
from app.services.source_parser import parse_source_note


def extract_phapdien_article_no(article_title: str | None) -> str | None:
    if not article_title:
        return None

    title = article_title.strip()

    match = re.match(r"^(Điều\s+[0-9]+(?:\.[0-9A-Za-zÀ-ỹ]+)*)\.", title)
    if match:
        return match.group(1).strip()

    match = re.search(r"(Điều\s+[0-9A-Za-zÀ-ỹ\.\-]+)", title)
    if match:
        return match.group(1).strip()

    return None


def extract_phapdien_heading(article_title: str | None, article_no: str | None) -> str | None:
    if not article_title:
        return None

    title = article_title.strip()

    if article_no and title.startswith(article_no):
        heading = title.replace(article_no, "", 1).strip()
        heading = heading.lstrip(".").strip()
        return heading or None

    parts = title.split(".", 1)
    if len(parts) == 2:
        return parts[1].strip()

    return title


def build_fallback_article_id(raw: dict, source_ref) -> str:
    anchor = (raw.get("article_anchor") or "").replace("#", "").strip()
    if anchor:
        return f"phapdien:{anchor}"

    article_title = raw.get("article_title") or "unknown_article"
    topic_number = raw.get("topic_number") or "unknown_topic"
    subject_number = raw.get("subject_number") or "unknown_subject"

    return f"phapdien:{topic_number}:{subject_number}:{article_title}"


def normalize_article(raw: dict) -> NormalizedLegalArticle | None:
    content_text = (raw.get("content_text") or "").strip()
    phapdien_article_title = (raw.get("article_title") or "").strip()

    if not content_text or not phapdien_article_title:
        return None

    source_ref = parse_source_note(raw.get("source_note_text"))

    phapdien_article_no = extract_phapdien_article_no(phapdien_article_title)
    phapdien_article_heading = extract_phapdien_heading(
        phapdien_article_title,
        phapdien_article_no,
    )

    if source_ref.relevant_article:
        article_id = source_ref.relevant_article
    else:
        article_id = build_fallback_article_id(raw, source_ref)

    return NormalizedLegalArticle(
        article_id=article_id,

        topic_number=raw.get("topic_number"),
        topic_title=raw.get("topic_title"),

        subject_id=raw.get("subject_id"),
        subject_title=raw.get("subject_title"),

        phapdien_article_anchor=raw.get("article_anchor"),
        phapdien_article_title=phapdien_article_title,
        phapdien_article_no=phapdien_article_no,
        phapdien_article_heading=phapdien_article_heading,

        source_article_no=source_ref.source_article_no,
        law_id=source_ref.law_id,
        doc_type=source_ref.doc_type,
        law_name=source_ref.law_name,
        issued_date=source_ref.issued_date,
        effective_date=source_ref.effective_date,

        relevant_doc=source_ref.relevant_doc,
        relevant_article=source_ref.relevant_article,

        chapter_title=raw.get("chapter_title"),

        source_note_text=raw.get("source_note_text"),
        source_links=raw.get("source_links") or [],
        related_note_text=raw.get("related_note_text"),

        content_text=content_text,
        content_char_len=raw.get("content_char_len") or len(content_text),
        content_word_count=raw.get("content_word_count") or len(content_text.split()),

        source_url=raw.get("source_url"),
        scraped_at=raw.get("scraped_at"),

        parse_status=source_ref.parse_status,
        parse_warnings=source_ref.parse_warnings,
    )