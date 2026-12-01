import pytest

from app.services.retrieval import Retriever


@pytest.mark.parametrize("question,expected", [
    ("What is data leakage?", "ml-leakage"),
    ("What are Python decorators?", "py-decorators"),
    ("How does a generator work?", "py-generators"),
    ("How does cross-validation work?", "ml-cv"),
    ("What is the difference between precision and recall?", "ml-metrics"),
    ("What is the capital of Jupiter?", None),
])
def test_retrieval_rubric(config, question, expected):
    results = Retriever(config.corpus_path).search(question)
    assert (results[0].id if results else None) == expected
