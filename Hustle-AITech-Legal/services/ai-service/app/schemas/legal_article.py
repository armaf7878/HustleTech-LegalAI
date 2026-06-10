from typing import Any, Optional
from pydantic import BaseModel, Field


class RawLegalArticle(BaseModel):
    subject_id: Optional[str] = None
    topic_id: Optional[str] = None
    topic_number: Optional[int] = None
    topic_title: Optional[str] = None
    subject_number: Optional[int] = None
    subject_title: Optional[str] = None

    article_anchor: Optional[str] = None
    article_title: Optional[str] = None
    chapter_title: Optional[str] = None

    source_note_text: Optional[str] = None
    source_links: Optional[list[Any]] = Field(default_factory=list)
    related_note_text: Optional[str] = None

    content_text: Optional[str] = None
    content_char_len: Optional[int] = None
    content_word_count: Optional[int] = None

    source_url: Optional[str] = None
    scraped_at: Optional[str] = None


class SourceLegalRef(BaseModel):
    raw_text: Optional[str] = None

    source_article_no: Optional[str] = None

    law_id: Optional[str] = None
    doc_type: Optional[str] = None
    law_name: Optional[str] = None

    issued_date: Optional[str] = None
    effective_date: Optional[str] = None

    relevant_doc: Optional[str] = None
    relevant_article: Optional[str] = None

    parse_status: str = "failed"
    parse_warnings: list[str] = Field(default_factory=list)


class NormalizedLegalArticle(BaseModel):
    article_id: str

    topic_number: Optional[int] = None
    topic_title: Optional[str] = None

    subject_id: Optional[str] = None
    subject_title: Optional[str] = None

    phapdien_article_anchor: Optional[str] = None
    phapdien_article_title: Optional[str] = None
    phapdien_article_no: Optional[str] = None
    phapdien_article_heading: Optional[str] = None

    source_article_no: Optional[str] = None
    law_id: Optional[str] = None
    doc_type: Optional[str] = None
    law_name: Optional[str] = None
    issued_date: Optional[str] = None
    effective_date: Optional[str] = None

    relevant_doc: Optional[str] = None
    relevant_article: Optional[str] = None

    chapter_title: Optional[str] = None

    source_note_text: Optional[str] = None
    source_links: list[Any] = Field(default_factory=list)
    related_note_text: Optional[str] = None

    content_text: str
    content_char_len: int = 0
    content_word_count: int = 0

    source_url: Optional[str] = None
    scraped_at: Optional[str] = None

    parse_status: str = "failed"
    parse_warnings: list[str] = Field(default_factory=list)