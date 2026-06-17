import re


class CitationValidator:
    ARTICLE_PATTERN = re.compile(r"Điều\s+[0-9]+[a-zA-Z]?", flags=re.IGNORECASE)

    def extract_articles_from_answer(self, answer: str) -> list[str]:
        output = []
        seen = set()
        for item in self.ARTICLE_PATTERN.findall(answer or ""):
            article = self.normalize_article_no(item)
            if article not in seen:
                seen.add(article)
                output.append(article)
        return output

    def normalize_article_no(self, article_no: str) -> str:
        value = re.sub(r"\s+", " ", (article_no or "").strip())
        match = re.search(r"Điều\s+([0-9]+[a-zA-Z]?)", value, flags=re.IGNORECASE)
        return f"Điều {match.group(1)}" if match else value

    def validate(self, answer: str, expected_articles: list[str]) -> dict:
        mentioned_articles = self.extract_articles_from_answer(answer)
        expected_normalized = []
        seen = set()
        for item in expected_articles:
            article_no = self.extract_article_no_from_relevant_article(item)
            if article_no and article_no not in seen:
                seen.add(article_no)
                expected_normalized.append(article_no)

        return {
            "valid": set(mentioned_articles) == set(expected_normalized),
            "mentioned_articles": mentioned_articles,
            "expected_articles": expected_normalized,
            "missing_articles": [
                item for item in expected_normalized if item not in mentioned_articles
            ],
            "extra_articles": [
                item for item in mentioned_articles if item not in expected_normalized
            ],
        }

    def extract_article_no_from_relevant_article(
        self,
        relevant_article: str | None,
    ) -> str | None:
        if not relevant_article:
            return None
        return self.normalize_article_no(relevant_article.split("|")[-1])
