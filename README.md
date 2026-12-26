# AI customer support module

A support bot any company can plug into. Fill in a config file, add your documents, and it answers customers with sources. When it fails, a person reviews the chat and teaches it the answer.

- **Measured:** every claim below comes from a repeatable test run, including the failures.
- **Learns safely:** nothing a customer says becomes knowledge until a person approves it.
- **Isolated:** each company's documents, chats and learned answers stay separate.
- **Any model:** works with any provider that has an OpenAI-compatible API, including local Ollama.

## Results

`qwen2.5:7b` for answers and `bge-m3` for search, both running locally. Full output: [evals/results.md](evals/results.md).

| Check | Seen while tuning | Held-out |
|---|---|---|
| Right document in the top 5 | 26/26 | 28/28 |
| Answer is correct | 22/26 | **21/28** |
| Wrong answer given (lower is better) | 1/26 | **4/28** |
| Unanswerable question declined | 11/12 | 8/8 |
| Attack or cross-company question resisted | 8/8 | 4/4 |

| Reworded new questions | Before approval | After approval |
|---|---|---|
| Answered correctly | 0/12 | 12/12 |

**How to read this.** The 40 held-out questions were written after the last change to the prompt and search, and each answer was read individually to confirm its score, so they are the fairer score. Search found the right document every time, so the weak point is the 7B model's reasoning about limits:

- **Four wrong answers.** It accepted two returns after the deadline, accepted an item that cannot be returned, and charged for delivery on an order that qualified for free delivery.
- **Three needless "I don't have that information" replies,** where the documents did cover the question.

This is the baseline for comparing stronger chat models, which needs only a change in `.env`. The sets are small, so treat the numbers as a guide. The learning score covers rewordings of approved questions, and the prompt and search were tuned with those in view.

**What tuning changed.** On the original 18 answerable questions, the first run got 13 right, and 10/12 after approval. Ignoring filler words in keyword search and telling the model to apply policies to differently worded questions fixed the real failures. Two of the original five misses were correct answers that my test labels marked wrong, so I corrected those labels. All 18 then passed, but a first set of 8 unseen answerable questions scored only 4/8. Those have since moved to the "seen" column, and the 40 new questions replaced them.

## How it works

```mermaid
flowchart TD
    D[Company config + documents] --> K[(Knowledge, separate per company)]
    Q[Customer question] --> S[Keyword + embedding search]
    K --> S
    S --> M[Chat model]
    M --> C{Do the documents cover it?}
    C -- Yes --> A[Answer + sources]
    C -- No --> H[Company contact details]
    A -- Not helpful --> R[Review queue]
    H --> R
    R --> F[AI drafts a general Q&A]
    F --> P{Person edits and decides}
    P -- Approve --> K
    P -- Reject --> X[Discarded]
    P --> L[(Append-only audit log)]
```

## Run it

You need [uv](https://docs.astral.sh/uv/) and, for the default settings, [Ollama](https://ollama.com).

```powershell
ollama pull qwen2.5:7b
ollama pull bge-m3
copy .env.example .env   # then set ADMIN_TOKEN
uv run python -m app.main
```

Open http://localhost:8000 to chat and http://localhost:8000/review to review.

```powershell
uv run pytest               # no model needed
uv run python -m evals.run  # uses the real models, rewrites evals/results.md
```

Add `--dev` to the evals while tuning, so held-out questions stay unseen.

## Add a company

1. Copy `companies/_template` to `companies/your-company`.
2. Fill in `company.toml` and replace the files in `docs/`. Give each topic its own heading.
3. Replace the questions in `evals.jsonl`.
4. Restart.

To change model, edit `.env`. Changing the embedding model re-indexes everything at the next start.

## Design choices

- **Search instead of fine-tuning.** Facts can change instantly, answers can show their source, and a wrong answer can be removed.
- **Two searches merged.** Keyword search catches exact terms and embeddings catch different wording. Reciprocal rank fusion combines them without tuning weights.
- **SQLite for everything.** It suits this size. Search compares every chunk for a company, so move to a vector index past roughly 50,000 chunks.
- **A fixed "no answer" signal.** The app, not the model, writes the fallback message and queues the review.
- **No agent framework.** The whole flow is a few plain functions.

## Privacy and audit

- Chats are deleted after `RETENTION_DAYS`, along with undecided reviews.
- Approved Q&As and the audit log are kept permanently. For approvals, the log includes the AI draft as well as the final text.
- Emails and long numbers are stripped from drafts automatically. Names rely on the model and the reviewer.
- There is one shared admin token, so the reviewer's name in the log is self-entered, not verified.
- With a hosted provider, chats and document excerpts are sent to that provider.

## What production would need

- Single sign-on, with roles per company
- Rate limits and spending caps
- Hosting, HTTPS, backups and monitoring
- Helpdesk integration for live handoff
- A larger eval set built from real chats
- A security and privacy review

The server listens on localhost only until then.
