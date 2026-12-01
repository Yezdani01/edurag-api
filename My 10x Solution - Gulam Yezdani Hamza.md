# My 10x Solution - Gulam Yezdani Hamza

**EduRag API · FlyRank Backend AI Engineering capstone**

## The problem

Students often know that a topic appeared somewhere in a course but cannot remember which lecture or section covered it. Switching between notes, transcripts and search results interrupts revision. A general AI answer can explain a topic without showing where the student's course supports that explanation.

EduRag aims to turn a ten-minute search across course material into a cited answer in under a minute. That is the 10x design target. The capstone verifies the answer flow and source lookup.

## How it works

A student registers, signs in and sends a question through a FastAPI endpoint. EduRag ranks ten bundled machine-learning and Python passages by similarity to the question. In live mode it sends the most relevant passages to Groq's `openai/gpt-oss-120b` and accepts a structured answer only when its cited IDs match the passages that were retrieved. If no passage meets the retrieval threshold, the API returns `insufficient_context`. An answer includes the source title, section and original excerpt so the student can check it.

SQLAlchemy saves each student's questions, answers and citations in SQLite or PostgreSQL. JWT authentication keeps history private. For live model calls, the backend records the outcome, provider token counts when available and an estimated cost using configured reference rates. The offline demo exercises retrieval, citations, authentication and persistence by returning the top passage directly.

| FlyRank concept | Implementation |
| --- | --- |
| API endpoints | Seven FastAPI endpoints with Swagger documentation and input validation |
| Database | SQLAlchemy persistence for accounts, history and model usage |
| Authentication | Scrypt password hashing and one-hour JWT bearer tokens |
| LLM integration | Groq generation with a JSON schema, application validation and a usage and cost log |
| RAG with citations | Passage retrieval and checked source IDs with section titles and excerpts |

**Swap.** I chose RAG with citations in place of PDF or email reporting because students need to find the original source as soon as they ask a question.

## Run it

From the repository root, run `sh setup.sh` and `.venv/bin/python -m scripts.run_demo`. Open Swagger at [127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), register, log in and authorize with the access token. Ask “What is data leakage?” to see the relevant section, then check your history. The demo uses local SQLite and the included notes.

For live generation, set `GROQ_API_KEY` in the local `.env` and start the API with `.venv/bin/python -m uvicorn app.main:app`. The repository README gives the full demo and test steps.
