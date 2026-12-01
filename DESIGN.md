# EduRag API design

Course material spreads across lectures, notes, and transcripts. Students lose time locating the passage that answers a question. A general assistant cannot reliably tell them where their own material supports an answer.

The primary user is a student revising from a fixed course corpus. The 10x target is to reduce a ten-minute manual lookup to a one-minute cited answer. This is a usage target.

The scope has five features: a FastAPI contract, a SQLite/PostgreSQL database, JWT accounts, a single Groq answer-generation task with validation and usage records, and RAG with citations. Cited RAG replaces PDF/email reporting because students need the relevant passage while they are studying.

The API retrieves matching notes, sends only those passages and the question to Groq, verifies the response and source IDs, and saves the result for the signed-in user. The offline demo selects an extract from the same retrieved notes. User-uploaded files are outside this capstone's scope.
