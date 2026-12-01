from dataclasses import dataclass
from typing import Literal

from app.schemas import Source
from app.services.llm import GroqAnswerer, Usage, invalid_output
from app.services.retrieval import Retriever

FALLBACK = "I couldn't find enough information in the course notes to answer that."


@dataclass(frozen=True)
class Answer:
    answer: str
    sources: list[Source]
    status: Literal["answered", "insufficient_context"]
    usage: Usage | None = None


class RagService:
    def __init__(self, retriever: Retriever, answerer: GroqAnswerer | None):
        self.retriever = retriever
        self.answerer = answerer

    def ask(self, question: str) -> Answer:
        passages = self.retriever.search(question)
        if not passages:
            return Answer(FALLBACK, [], "insufficient_context")
        if self.answerer is None:
            best = passages[0]
            return Answer(best.excerpt, [best], "answered")

        reply, usage = self.answerer.complete(question, passages)
        if reply.status == "insufficient_context":
            if reply.answer or reply.source_ids:
                raise invalid_output(usage)
            return Answer(FALLBACK, [], "insufficient_context", usage)

        allowed = {source.id: source for source in passages}
        ids = list(dict.fromkeys(reply.source_ids))
        if not reply.answer or not ids or any(item not in allowed for item in ids):
            raise invalid_output(usage)
        return Answer(reply.answer, [allowed[item] for item in ids], "answered", usage)
