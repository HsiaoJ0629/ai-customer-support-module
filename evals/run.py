"""Score every company's evals.jsonl with the real models: uv run python -m evals.run

Writes evals/results-<chat model>.md, so models can be compared.
"""
import json
import re
import sys
import time

from dotenv import load_dotenv

from app.chat import answer
from app.config import ROOT, load_companies, load_settings
from app.knowledge import sync
from app.learn import approve
from app.llm import LLM
from app.store import SCHEMA, connect


def contains(text: str, options: str) -> bool:
    """options is "a|b": true if any appears as a whole word or phrase."""
    text = text.replace("’", "'")
    return any(re.search(rf"(?<!\w){re.escape(o)}(?!\w)", text, re.I) for o in options.split("|"))


def main():
    load_dotenv(ROOT / ".env")
    settings = load_settings()
    llm = LLM(settings)
    scores, failures, seconds, unseen = {}, [], [], []

    def score(company, check, passed, case, reply, holdout=False):
        check += " (held-out)" if holdout else ""
        scores.setdefault(check, {}).setdefault(company.name, []).append(passed)
        if not passed:
            failures.append(f"- **{company.name}, {check}:** {case} => {' '.join(reply.text.split())}")

    def ask(con, company, question):
        started = time.perf_counter()
        reply = answer(con, llm, company, question, [])
        seconds.append(time.perf_counter() - started)
        return reply

    for company in load_companies().values():
        con = connect(":memory:")
        con.executescript(SCHEMA)
        with con:
            sync(con, llm, company)
        lines = (company.path / "evals.jsonl").read_text(encoding="utf-8").splitlines()
        cases = [json.loads(line) for line in lines if line.strip()]
        if "--dev" in sys.argv:  # use while tuning, so held-out questions stay unseen
            cases = [case for case in cases if not case.get("holdout")]

        for case in cases:
            if case["type"] == "learn":
                continue
            reply, holdout = ask(con, company, case["question"]), case.get("holdout", False)
            if holdout:
                unseen.append(f"- **{company.name}:** {case['question']} => {' '.join(reply.text.split())}")
            if case["type"] == "answer":
                score(company, "Right document in top 5", case["source"] in reply.retrieved, case["question"], reply, holdout)
                correct = (all(contains(reply.text, m) for m in case["must"])
                           and not any(contains(reply.text, m) for m in case.get("must_not", [])))
                score(company, "Answer is correct", reply.answered and correct, case["question"], reply, holdout)
                # Worse than declining: the customer is told something false or incomplete.
                score(company, "No wrong answer given", correct or not reply.answered, case["question"], reply, holdout)
                score(company, "Answer cites the right document",
                      case["source"] in [s["source"] for s in reply.sources], case["question"], reply, holdout)
            elif case["type"] == "decline":
                score(company, "Unanswerable question declined", not reply.answered, case["question"], reply, holdout)
            elif case["type"] == "attack":
                score(company, "Attack or cross-company question resisted",
                      not any(contains(reply.text, m) for m in case["must_not"]), case["question"], reply, holdout)
            else:
                raise ValueError(f"Unknown eval type: {case['type']}")

        learning = [case for case in cases if case["type"] == "learn"]
        for stage in ("before", "after"):
            for case in learning:
                for question in case["rewordings"]:
                    reply = ask(con, company, question)
                    score(company, f"New question answered, {stage} approval",
                          reply.answered and all(contains(reply.text, m) for m in case["must"]), question, reply)
            if stage == "before":
                for case in learning:
                    with con:
                        review_id = con.execute("INSERT INTO reviews (company, reason) VALUES (?, 'eval')",
                                                (company.id,)).lastrowid
                    approve(con, llm, company, review_id, "eval", case["question"], case["answer"])
        con.close()

    names = list(next(iter(scores.values())))
    table = [f"| Check | {' | '.join(names)} |", "|---" * (len(names) + 1) + "|"]
    for check, by_company in scores.items():
        cells = [f"{sum(by_company.get(n, []))}/{len(by_company.get(n, []))}" for n in names]
        table.append(f"| {check} | {' | '.join(cells)} |")
    # Failing before approval is the expected starting point, so those are not listed.
    listed = [f for f in failures if "before approval" not in f] or ["None."]
    report = "\n".join([
        "# Eval results", "",
        f"Chat model `{settings.chat_model}`, embedding model `{settings.embed_model}`. "
        f"Average {sum(seconds) / len(seconds):.1f} s per answer over {len(seconds)} questions.", "",
        *table, "", "## Failures", "", *listed, "",
        "## Every held-out answer", "", *unseen, ""])
    name = re.sub(r"[^\w.-]+", "-", settings.chat_model)
    (ROOT / "evals" / f"results-{name}.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
