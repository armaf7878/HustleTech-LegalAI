import re


class CitationValidator:
    ARTICLE_PATTERN = re.compile(r"Điều\s+[0-9]+[a-zA-Z]?", flags=re.IGNORECASE)

    def extract_articles_from_answer(self, answer: str) -> list[str]:
        matches = self.ARTICLE_PATTERN.findall(answer or "")

        normalized = []
        seen = set()

        for item in matches:
            article = self.normalize_article_no(item)

            if article not in seen:
                seen.add(article)
                normalized.append(article)

        return normalized

    def normalize_article_no(self, article_no: str) -> str:
        article_no = article_no.strip()
        article_no = re.sub(r"\s+", " ", article_no)

        match = re.search(r"Điều\s+([0-9]+[a-zA-Z]?)", article_no, flags=re.IGNORECASE)
        if not match:
            return article_no

        return f"Điều {match.group(1)}"

    def validate(self, answer: str, expected_articles: list[str]) -> dict:
        mentioned_articles = self.extract_articles_from_answer(answer)

        expected_normalized = []
        seen = set()

        for item in expected_articles:
            article_no = self.extract_article_no_from_relevant_article(item)

            if article_no and article_no not in seen:
                seen.add(article_no)
                expected_normalized.append(article_no)

        missing_articles = [
            article
            for article in expected_normalized
            if article not in mentioned_articles
        ]

        extra_articles = [
            article
            for article in mentioned_articles
            if article not in expected_normalized
        ]

        return {
            "valid": len(missing_articles) == 0 and len(extra_articles) == 0,
            "mentioned_articles": mentioned_articles,
            "expected_articles": expected_normalized,
            "missing_articles": missing_articles,
            "extra_articles": extra_articles,
        }

    def extract_article_no_from_relevant_article(self, relevant_article: str | None) -> str | None:
        if not relevant_article:
            return None

        # Format: law_id|law_name|Điều X
        parts = relevant_article.split("|")
        if not parts:
            return None

        article_no = parts[-1].strip()
        return self.normalize_article_no(article_no)