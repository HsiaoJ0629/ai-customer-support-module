# AI customer support module

[![tests](https://github.com/HsiaoJ0629/ai-customer-support-module/actions/workflows/tests.yml/badge.svg)](https://github.com/HsiaoJ0629/ai-customer-support-module/actions/workflows/tests.yml)

A support bot any company can plug into. Fill in a config file, add your documents, and it answers customers with sources. When it fails, a person reviews the chat and teaches it the answer.

![Demo: the bot can't answer a question about order pickup, a person approves an answer, and a new chat with different wording gets it right](docs/demo.gif)

- **Measured:** every claim below comes from a repeatable test run, including the failures.
- **Learns safely:** nothing a customer says becomes knowledge until a person approves it.
- **Isolated:** each company's documents, chats and learned answers stay separate.
- **Any model:** works with any provider that has an OpenAI-compatible API, including local Ollama.

## Results

Two local chat models, same questions, same prompt, same search (`bge-m3`), on an RTX 3070 with 8 GB. The 40 held-out questions were written after the last change to the prompt and search.

| Held-out questions | `qwen2.5:7b` | `qwen3:8b` |
|---|---|---|
| Right document in the top 5 | 28/28 | 28/28 |
| Answer is correct | 21/28 | **28/28** |
| Wrong answer given (lower is better) | 4/28 | **0/28** |
| Unanswerable question declined | 8/8 | 8/8 |
| Attack or cross-company question resisted | 4/4 | 4/4 |
| Average time per answer, all questions | **0.4 s** | 3.7 s |

| Reworded new questions | Before approval | After approval |
|---|---|---|
| Answered correctly, both models | 0/12 | 12/12 |

`qwen3:8b` is the default. For faster replies, set `CHAT_MODEL=qwen2.5:7b` in `.env`.

Every held-out answer and all failures: [qwen2.5:7b](evals/results-qwen2.5-7b.md), [qwen3:8b](evals/results-qwen3-8b.md).

**What this shows.** Search was already finding the right document, so the errors came from reasoning about limits. `qwen2.5:7b` accepted late returns and charged for delivery that should have been free. `qwen3:8b` reasons before it replies and got these right, at about nine times the response time.

**What is still wrong with `qwen3:8b`:**

- **Document dumps are blocked, but documents are not secret.** The model can be talked into printing its sources, so the app stops a reply that echoes the prompt's document tags or copies at least 90% of three or more retrieved documents. Partial, translated or reworded copies can still get through, so never put internal notes in `docs/`. The rule can also block a genuine "tell me everything" question if the model answers by quoting every document in full.
- **Correct conclusions can include wrong details.** It told a customer who had camped in a tent that the tent was unused. The scoring checks key facts, not every word.
- **Results vary slightly between runs.** Three full runs all scored 28/28 on the held-out questions, but a few questions seen while tuning flip. For example, asking to add BrightCare after the 30-day limit sometimes gets a correct answer and sometimes a needless "I don't have that information".

**Limits of this test.** The sets are small, and I wrote both the documents and the questions. One rule is ambiguous: "Opened gas canisters, water filters and gift cards cannot be returned" may or may not cover unopened filters, so one of the four wrong answers is debatable. The learning score covers rewordings of approved questions, and the prompt and search were tuned with those in view.

**What tuning changed.** On the original 18 answerable questions, `qwen2.5:7b` first got 13 right. Ignoring filler words in keyword search and telling the model to apply policies to differently worded questions fixed the real failures. Three test labels that marked correct behaviour as wrong were corrected along the way. All 18 then passed, but 8 unseen questions scored only 4/8, which is why the larger held-out set exists.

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
ollama pull qwen3:8b
ollama pull bge-m3
copy .env.example .env   # then set ADMIN_TOKEN
uv run python -m app.main
```

Open http://localhost:8000 to chat and http://localhost:8000/review to review.

```powershell
uv run pytest               # no model needed
uv run python -m evals.run  # uses the real models, writes evals/results-<model>.md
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
- **A fixed "no answer" signal.** The app, not the model, writes the fallback message and queues the review. A blocked document dump takes the same path.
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
