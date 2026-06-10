import re
from app.schemas.legal_article import SourceLegalRef


DOC_TYPES = [
    "Bộ luật",
    "Luật",
    "Nghị định",
    "Thông tư",
    "Quyết định",
    "Nghị quyết",
    "Pháp lệnh",
    "Thông tư liên tịch",
    "Nghị định liên tịch",
]


def clean_text(text: str | None) -> str:
    if not text:
        return ""

    text = text.strip()
    text = text.strip("()")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_source_article_no(text: str) -> str | None:
    match = re.search(r"\bĐiều\s+([0-9]+[a-zA-Z]?)\b", text, flags=re.IGNORECASE)
    if not match:
        return None

    return f"Điều {match.group(1)}"


def extract_law_id(text: str) -> str | None:
    """
    Lấy mã văn bản ngay sau 'Điều X <loại văn bản> số'.
    Tránh lấy nhầm mã văn bản được nhắc trong tên văn bản.
    """

    doc_type = extract_doc_type(text)

    if doc_type:
        pattern = rf"\bĐiều\s+[0-9]+[a-zA-Z]?\s+{re.escape(doc_type)}\s+số\s+([0-9]+/[0-9]{{4}}/[A-ZĐ\-]+[A-Z0-9\-]*)"
        match = re.search(pattern, text, flags=re.IGNORECASE)

        if match:
            return match.group(1).strip().rstrip(",")

        pattern = rf"\bĐiều\s+[0-9]+[a-zA-Z]?\s+{re.escape(doc_type)}\s+số\s+([0-9]+/[A-ZĐ\-]+)"
        match = re.search(pattern, text, flags=re.IGNORECASE)

        if match:
            return match.group(1).strip().rstrip(",")

    # Fallback cũ
    patterns = [
        r"số\s+([0-9]+/[0-9]{4}/[A-ZĐ\-]+[A-Z0-9\-]*)",
        r"số\s+([0-9]+/[A-ZĐ\-]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip().rstrip(",")

    return None


def extract_doc_type(text: str) -> str | None:
    """
    Lấy loại văn bản gốc ngay sau 'Điều X'.
    Không scan toàn bộ text vì tên văn bản có thể chứa loại văn bản khác.

    Ví dụ:
    'Điều 1 Thông tư số 46/2014/TT-BCA Quy định chi tiết ... Nghị định số 06/...'
    => doc_type phải là 'Thông tư', không phải 'Nghị định'
    """

    # Ưu tiên lấy loại văn bản ngay sau Điều X
    match = re.search(
        r"\bĐiều\s+[0-9]+[a-zA-Z]?\s+(.+?)\s+số\s+",
        text,
        flags=re.IGNORECASE,
    )

    if match:
        candidate = match.group(1).strip()

        for doc_type in sorted(DOC_TYPES, key=len, reverse=True):
            if candidate.lower() == doc_type.lower():
                return doc_type

    # Fallback: chỉ scan phần đầu, không scan toàn bộ text
    head = text[:120]

    for doc_type in sorted(DOC_TYPES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(doc_type)}\b", head, flags=re.IGNORECASE):
            return doc_type

    return None


def extract_issued_date(text: str) -> str | None:
    """
    Lấy ngày ban hành gần nhất trước cụm 'của ...' hoặc trước cụm 'có hiệu lực'.
    Hỗ trợ:
    - ngày 03/12/2004
    - ngày 09 tháng 01 năm 2013
    """

    before_effective = re.split(
        r"có hiệu lực thi hành kể từ ngày",
        text,
        flags=re.IGNORECASE,
    )[0]

    # Ưu tiên format dd/mm/yyyy
    dates_slash = re.findall(
        r"ngày\s+([0-9]{2}/[0-9]{2}/[0-9]{4})",
        before_effective,
        flags=re.IGNORECASE,
    )

    if dates_slash:
        return dates_slash[-1]

    # Hỗ trợ format: ngày 09 tháng 01 năm 2013
    dates_vn = re.findall(
        r"ngày\s+([0-9]{1,2})\s+tháng\s+([0-9]{1,2})\s+năm\s+([0-9]{4})",
        before_effective,
        flags=re.IGNORECASE,
    )

    if dates_vn:
        day, month, year = dates_vn[-1]
        return f"{int(day):02d}/{int(month):02d}/{year}"

    return None


def extract_effective_date(text: str) -> str | None:
    match = re.search(
        r"có hiệu lực thi hành kể từ ngày\s+([0-9]{2}/[0-9]{2}/[0-9]{4})",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        return match.group(1)

    return None


def extract_law_name(text: str, doc_type: str | None, law_id: str | None) -> str | None:
    if not doc_type or not law_id:
        return None

    start_pattern = rf"\bĐiều\s+[0-9]+[a-zA-Z]?\s+{re.escape(doc_type)}\s+số\s+{re.escape(law_id)}\s+"
    start_match = re.search(start_pattern, text, flags=re.IGNORECASE)

    if not start_match:
        # fallback nếu thiếu chữ Điều ở đầu
        start_pattern = rf"{re.escape(doc_type)}\s+số\s+{re.escape(law_id)}\s+"
        start_match = re.search(start_pattern, text, flags=re.IGNORECASE)

    if not start_match:
        return None

    after_law_id = text[start_match.end():].strip()

    # Cắt phần hiệu lực
    after_law_id = re.split(
        r",?\s*có hiệu lực thi hành kể từ ngày",
        after_law_id,
        flags=re.IGNORECASE,
    )[0].strip(" ,.;")

    # Cắt phần ngày ban hành ở CUỐI tên văn bản:
    # "... ngày 16/10/2014 của Bộ Công an"
    after_law_id = re.sub(
        r"\s+ngày\s+[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}\s+của\s+.+$",
        "",
        after_law_id,
        flags=re.IGNORECASE,
    ).strip(" ,.;")

    # "... ngày 09 tháng 01 năm 2013 của Chính phủ"
    after_law_id = re.sub(
        r"\s+ngày\s+[0-9]{1,2}\s+tháng\s+[0-9]{1,2}\s+năm\s+[0-9]{4}\s+của\s+.+$",
        "",
        after_law_id,
        flags=re.IGNORECASE,
    ).strip(" ,.;")

    if not after_law_id:
        return None

    return normalize_law_name(doc_type, after_law_id)


def normalize_law_name(doc_type: str, title: str | None) -> str | None:
    if not title:
        return None

    title = title.strip()

    # Nếu title đã bắt đầu bằng loại văn bản thì giữ nguyên.
    if title.lower().startswith(doc_type.lower()):
        return title

    return f"{doc_type} {title}".strip()


def parse_source_note(source_note_text: str | None) -> SourceLegalRef:
    raw = source_note_text or ""
    text = clean_text(raw)

    warnings: list[str] = []

    if not text:
        return SourceLegalRef(
            raw_text=raw,
            parse_status="failed",
            parse_warnings=["empty_source_note_text"],
        )

    source_article_no = extract_source_article_no(text)
    law_id = extract_law_id(text)
    doc_type = extract_doc_type(text)
    issued_date = extract_issued_date(text)
    effective_date = extract_effective_date(text)
    law_name = extract_law_name(text, doc_type, law_id)

    if not source_article_no:
        warnings.append("missing_source_article_no")
    if not law_id:
        warnings.append("missing_law_id")
    if not doc_type:
        warnings.append("missing_doc_type")
    if not law_name:
        warnings.append("missing_law_name")

    relevant_doc = None
    relevant_article = None

    if law_id and law_name:
        relevant_doc = f"{law_id}|{law_name}"

    if law_id and law_name and source_article_no:
        relevant_article = f"{law_id}|{law_name}|{source_article_no}"

    parse_status = "success" if law_id and law_name and source_article_no else "partial"

    return SourceLegalRef(
        raw_text=raw,
        source_article_no=source_article_no,
        law_id=law_id,
        doc_type=doc_type,
        law_name=law_name,
        issued_date=issued_date,
        effective_date=effective_date,
        relevant_doc=relevant_doc,
        relevant_article=relevant_article,
        parse_status=parse_status,
        parse_warnings=warnings,
    )