# Verification evidence

The capstone passed 19 automated tests on Python 3.13. A fresh virtual environment installed the pinned dependencies. The documented demo launcher was exercised over local HTTP through registration, login, profile, cited answer, out-of-course question, history and deletion. An automated test reopened the SQLite database through a new app instance and recovered the same history.

## Retrieval rubric

Each in-course question passes when its expected passage ranks first. The out-of-course case passes when retrieval returns zero passages. All six cases passed.

| Question | Expected and observed result |
| --- | --- |
| What is data leakage? | `ml-leakage` |
| What are Python decorators? | `py-decorators` |
| How does a generator work? | `py-generators` |
| How does cross-validation work? | `ml-cv` |
| What is the difference between precision and recall? | `ml-metrics` |
| What is the capital of Jupiter? | No source |

## Failure and ownership checks

The test suite checks absent and invalid JWTs, invalid input with redacted request values, duplicate accounts, wrong passwords, private history and cross-account deletion. Simulated Groq responses cover valid citations, invented IDs, insufficient context, malformed output, rate limits, server errors, timeouts and a missing API key. The tests verify persisted usage for provider attempts and exclusion of failed answers from chat history.

## Live generation

One request was sent to Groq using `openai/gpt-oss-120b`: “What is data leakage?” The API returned an answer citing `ml-leakage`, the matching course passage, and a persisted history entry. The answer correctly described leakage as using information during training or evaluation that would be unavailable at prediction time. The usage record reported 338 input tokens and 69 output tokens, with an estimated reference cost of `$0.00016053`. This check covers one grounded live response.

The HTTP walkthrough and persistence tests used SQLite. The local PostgreSQL smoke test reached a host restriction on shared memory when trying to initialize a throwaway server, so PostgreSQL connectivity was not verified here.
