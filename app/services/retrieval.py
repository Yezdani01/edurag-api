import json
import math
import re
from collections import Counter
from pathlib import Path

from app.schemas import Source

WORD = re.compile(r"[a-z][a-z0-9]+")
STOP = frozenset(
    "a an and are as at be by can could did do does for from had has have how i in is it its "
    "me my of on or should so than that the their them then there these they this those to use "
    "was we were what when where which who why will with would you your".split()
)


def terms(text: str) -> Counter[str]:
    words = WORD.findall(text.lower())
    return Counter(
        word.removesuffix("s") if len(word) > 4 and word.endswith("s") else word
        for word in words if word not in STOP
    )


def unit_vector(counts: Counter, idf: dict[str, float], unknown_weight: float) -> dict[str, float]:
    weights = {
        term: (1 + math.log(count)) * idf.get(term, unknown_weight)
        for term, count in counts.items()
    }
    length = math.sqrt(sum(weight * weight for weight in weights.values()))
    return {term: weight / length for term, weight in weights.items()}


class Retriever:
    def __init__(self, corpus_path: Path):
        rows = json.loads(corpus_path.read_text(encoding="utf-8"))
        self.sources = [Source.model_validate(row) for row in rows]
        if not self.sources or len({source.id for source in self.sources}) != len(self.sources):
            raise ValueError("The corpus must contain at least one passage and unique source IDs.")
        counts = [
            terms(source.section) + terms(f"{source.section} {source.excerpt}")
            for source in self.sources
        ]
        frequency = Counter(term for passage in counts for term in passage)
        size = len(counts)
        self.idf = {term: math.log((size + 1) / (count + 1)) + 1 for term, count in frequency.items()}
        self.unknown_weight = math.log(size + 1) + 1
        self.vectors = [unit_vector(passage, self.idf, self.unknown_weight) for passage in counts]

    def search(self, question: str) -> list[Source]:
        query = unit_vector(terms(question), self.idf, self.unknown_weight)
        scores = [
            sum(weight * document.get(term, 0.0) for term, weight in query.items())
            for document in self.vectors
        ]
        ranked = sorted(zip(scores, self.sources), key=lambda pair: pair[0], reverse=True)
        cutoff = max(0.14, ranked[0][0] * 0.6)
        return [source for score, source in ranked[:3] if score >= cutoff]
