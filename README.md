# EduRag API

EduRag helps students answer questions from course notes and find the original passage. The API ranks the notes against a question, returns the supporting section and excerpt, and keeps each student's question history private.

## Start locally

Use Python 3.11–3.13 on macOS or Linux. The first command installs dependencies and generates a local JWT secret. The second starts the offline demo with SQLite and ten bundled machine-learning and Python passages.

```bash
sh setup.sh
.venv/bin/python -m scripts.run_demo
```

Open [Swagger UI](http://127.0.0.1:8000/docs). Swagger loads its UI assets from a CDN. The API and demo answers run locally. A fresh clone needs internet access for the initial package installation.

## Five-minute demo

1. Run `GET /health` and look for `"mode": "demo"`.
2. Register in `POST /api/v1/auth/register` using an example email such as `reviewer@example.com` and a password of at least 12 characters. Use `POST /api/v1/auth/login` with the same JSON fields, `email` and `password`.
3. Open **Authorize** and paste the returned `access_token`. Try `GET /api/v1/users/me`.
4. Send `{"question":"What is data leakage?"}` to `POST /api/v1/chat/ask`. Look for the `ml-leakage` source, the course section and the exact excerpt. Ask `What is the capital of Jupiter?` to see `insufficient_context` and an empty source list.
5. Open `GET /api/v1/chat/history`. The two results belong to the signed-in student. Restart and repeat the history request to see persistence. Delete a record using its ID with `DELETE /api/v1/chat/history/{chat_id}`.

The sample passages live in [data/chunks.json](data/chunks.json) and load on startup. The demo database is `demo.db`. In demo mode, an answer is the top retrieved excerpt.

## Enable live Groq answers

Stop the demo and place your Groq API key in `GROQ_API_KEY` in the local `.env`. Keep `EDURAG_MODE=groq`. The defaults are `https://api.groq.com/openai/v1` and `openai/gpt-oss-120b`.

```bash
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The default live database is `edurag.db`. Register and log in once in live mode, then repeat the demo questions. SQLite works out of the box. To use an existing PostgreSQL database, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME` in `.env`. Tables are created at startup.

The live path uses the OpenAI Python SDK and Groq's JSON-schema feature. It records the model, outcome, reported input and output tokens, and an estimated USD cost using the configured reference rates. The reference rates in `.env.example` come from [Groq’s model page](https://console.groq.com/docs/model/openai/gpt-oss-120b). Update the rates if you change models. The estimate does not account for caching discounts or free-tier billing. Clearing either rate keeps token accounting and leaves the estimate empty. Use the offline mode for a credential-free, zero-API-cost demo.

## Five FlyRank concepts

| Concept | Where it lives |
| --- | --- |
| API endpoints | [app/main.py](app/main.py) and [app/routes](app/routes) define seven routes, validation and status codes. |
| Database | [app/database.py](app/database.py) and [app/models.py](app/models.py) persist users, question history and usage via SQLAlchemy. |
| Authentication | [app/security.py](app/security.py) hashes passwords with scrypt and issues one-hour JWTs. [app/dependencies.py](app/dependencies.py) checks those tokens. |
| LLM integration | [app/services/llm.py](app/services/llm.py) requests structured Groq output. [app/routes/chat.py](app/routes/chat.py) persists provider outcome, usage and cost estimates. |
| RAG with citations | [app/services/retrieval.py](app/services/retrieval.py) ranks passages using TF-IDF and cosine similarity. [app/services/rag.py](app/services/rag.py) validates citations against retrieved passage IDs. |

**Swap.** RAG with citations replaces PDF or email reporting because a student needs an immediate path back to the course material while studying.

The original EduRag used the same retrieve–rank–prompt flow for course PDFs and transcripts. This capstone uses a small bundled corpus and lexical retrieval so a reviewer can run it without embedding downloads. The original UI and private study files stay in the local project copy.

## API contract

| Endpoint | Success | Purpose |
| --- | --- | --- |
| `GET /health` | 200 | Database check, answer mode and key configuration |
| `POST /api/v1/auth/register` | 201 | Register an account |
| `POST /api/v1/auth/login` | 200 | Get a bearer token |
| `GET /api/v1/users/me` | 200 | Read the signed-in account |
| `POST /api/v1/chat/ask` | 201 | Save an answer with citations or an insufficient-context result |
| `GET /api/v1/chat/history` | 200 | Read your own history with `limit` and `offset` |
| `DELETE /api/v1/chat/history/{chat_id}` | 204 | Delete your own history item |

Protected routes return 401 for missing or invalid credentials. Duplicate registration returns 409. Invalid input returns 422. Missing history and history owned by another student both return 404 on deletion. Live answer errors return 502 for a provider failure or invalid output, 503 for a missing key or provider rate limit, and 504 for a timeout. Failed model attempts may leave usage records, while failed answers stay out of chat history.

## Verification and scope

Run `.venv/bin/python -m pytest -q`. [EVIDENCE.md](EVIDENCE.md) lists the retrieval rubric, provider simulations and the end-to-end checks. [DESIGN.md](DESIGN.md) and [BUILDLOG.md](BUILDLOG.md) explain the decisions.

Retrieval can miss paraphrases with little word overlap. Citation validation confirms that source IDs came from the retrieved set. Evaluating whether every generated claim is supported requires reading the cited excerpts. The capstone covers a fixed corpus, so file uploads and a custom learner interface are outside scope.
