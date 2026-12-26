import asyncio
import logging
import secrets
import time
from contextlib import asynccontextmanager
from typing import Annotated

import uvicorn
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAIError
from pydantic import BaseModel, StringConstraints

from . import learn
from .chat import answer
from .config import ROOT, Company, ConfigError, Settings, load_companies, load_settings
from .knowledge import sync
from .llm import LLM
from .store import SCHEMA, connect, now, purge

log = logging.getLogger("support")
STATIC = ROOT / "app" / "static"


def text(limit: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)]


class ChatIn(BaseModel):
    message: text(1000)
    conversation_id: str | None = None


class FeedbackIn(BaseModel):
    conversation_id: str
    message_id: int


class DecisionIn(BaseModel):
    reviewer: text(80)


class ApproveIn(DecisionIn):
    question: text(300)
    answer: text(1200)


def create_app(settings: Settings, companies: dict[str, Company], llm, db_path) -> FastAPI:
    def clean_up():
        con = connect(db_path)
        try:
            log.info("deleted %d old chats", purge(con, settings.retention_days))
        finally:
            con.close()

    async def clean_up_daily():
        while True:
            await asyncio.sleep(24 * 60 * 60)
            try:
                await asyncio.to_thread(clean_up)
            except Exception:
                log.exception("chat clean-up failed, trying again tomorrow")

    @asynccontextmanager
    async def lifespan(_):
        con = connect(db_path)
        try:
            con.executescript(SCHEMA)
            for company in companies.values():
                with con:
                    sync(con, llm, company)
        finally:
            con.close()
        clean_up()
        task = asyncio.create_task(clean_up_daily())
        yield
        task.cancel()

    app = FastAPI(title="AI customer support module", lifespan=lifespan)

    def database():
        con = connect(db_path)
        try:
            yield con
        finally:
            con.close()

    def company_for(company_id: str) -> Company:
        if company_id not in companies:
            raise HTTPException(404, "Unknown company")
        return companies[company_id]

    def admin(x_admin_token: Annotated[str, Header()] = ""):
        if not secrets.compare_digest(x_admin_token.encode(), settings.admin_token.encode()):
            raise HTTPException(401, "Wrong admin token")

    Db = Annotated[object, Depends(database)]
    Selected = Annotated[Company, Depends(company_for)]

    @app.exception_handler(OpenAIError)
    def model_failed(_, exc):
        log.error("model provider failed: %s status=%s", type(exc).__name__, getattr(exc, "status_code", None))
        return JSONResponse({"detail": "The assistant is unavailable right now. Please try again."}, 502)

    @app.exception_handler(learn.NotPending)
    def already_decided(_, exc):
        return JSONResponse({"detail": "This item was already decided. Refresh the page."}, 409)

    @app.get("/", include_in_schema=False)
    def chat_page():
        return FileResponse(STATIC / "chat.html")

    @app.get("/review", include_in_schema=False)
    def review_page():
        return FileResponse(STATIC / "review.html")

    @app.get("/api/companies")
    def list_companies():
        return [{"id": c.id, "name": c.name, "description": c.description} for c in companies.values()]

    @app.post("/api/companies/{company_id}/chat")
    def chat(body: ChatIn, company: Selected, con: Db):
        conversation_id, history = body.conversation_id, []
        if conversation_id:
            if not con.execute("SELECT 1 FROM conversations WHERE id = ? AND company = ?",
                               (conversation_id, company.id)).fetchone():
                raise HTTPException(404, "Unknown conversation")
            history = [dict(row) for row in con.execute(
                "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id", (conversation_id,))]
        else:
            conversation_id = secrets.token_urlsafe(16)

        started = time.perf_counter()
        reply = answer(con, llm, company, body.message, history)
        log.info("company=%s answered=%s tokens=%d seconds=%.1f",
                 company.id, reply.answered, reply.tokens, time.perf_counter() - started)

        with con:
            con.execute("INSERT INTO conversations VALUES (?, ?, ?) "
                        "ON CONFLICT (id) DO UPDATE SET updated_at = excluded.updated_at",
                        (conversation_id, company.id, now()))
            add = "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)"
            con.execute(add, (conversation_id, "user", body.message))
            message_id = con.execute(add, (conversation_id, "assistant", reply.text)).lastrowid
            if not reply.answered:
                con.execute("INSERT INTO reviews (company, message_id, reason) VALUES (?, ?, 'no answer')",
                            (company.id, message_id))
        return {"conversation_id": conversation_id, "message_id": message_id, "text": reply.text,
                "answered": reply.answered, "sources": reply.sources}

    @app.post("/api/companies/{company_id}/feedback", status_code=204)
    def thumbs_down(body: FeedbackIn, company: Selected, con: Db):
        if not con.execute(
                "SELECT 1 FROM messages m JOIN conversations c ON c.id = m.conversation_id "
                "WHERE m.id = ? AND m.role = 'assistant' AND c.id = ? AND c.company = ?",
                (body.message_id, body.conversation_id, company.id)).fetchone():
            raise HTTPException(404, "Unknown message")
        with con:
            con.execute("INSERT OR IGNORE INTO reviews (company, message_id, reason) VALUES (?, ?, 'thumbs down')",
                        (company.id, body.message_id))

    @app.get("/api/companies/{company_id}/reviews", dependencies=[Depends(admin)])
    def list_reviews(company: Selected, con: Db):
        def rows(sql):
            return [dict(row) for row in con.execute(sql, (company.id,))]

        pending = rows("SELECT id, message_id, reason, draft_question, draft_answer FROM reviews "
                       "WHERE company = ? AND status = 'pending' ORDER BY id")
        for item in pending:
            item["transcript"] = learn.transcript(con, item.pop("message_id"))
        return {
            "pending": pending,
            "learned": rows("SELECT id, question, answer FROM reviews "
                            "WHERE company = ? AND status = 'approved' ORDER BY id DESC"),
            "audit": rows("SELECT at, reviewer, action, review_id, before, after FROM audit "
                          "WHERE company = ? ORDER BY id DESC LIMIT 50"),
        }

    @app.post("/api/companies/{company_id}/reviews/{review_id}/draft", dependencies=[Depends(admin)])
    def draft_review(review_id: int, company: Selected, con: Db):
        return learn.draft(con, llm, company, review_id)

    @app.post("/api/companies/{company_id}/reviews/{review_id}/approve", status_code=204,
              dependencies=[Depends(admin)])
    def approve_review(review_id: int, body: ApproveIn, company: Selected, con: Db):
        learn.approve(con, llm, company, review_id, body.reviewer, body.question, body.answer)

    @app.post("/api/companies/{company_id}/reviews/{review_id}/reject", status_code=204,
              dependencies=[Depends(admin)])
    def reject_review(review_id: int, body: DecisionIn, company: Selected, con: Db):
        learn.reject(con, company, review_id, body.reviewer)

    @app.post("/api/companies/{company_id}/reviews/{review_id}/remove", status_code=204,
              dependencies=[Depends(admin)])
    def remove_learned(review_id: int, body: DecisionIn, company: Selected, con: Db):
        learn.remove(con, llm, company, review_id, body.reviewer)

    app.mount("/static", StaticFiles(directory=STATIC))
    return app


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    load_dotenv(ROOT / ".env")
    try:
        settings, companies = load_settings(), load_companies()
    except ConfigError as exc:
        raise SystemExit(f"Configuration problem: {exc}")
    uvicorn.run(create_app(settings, companies, LLM(settings), ROOT / "support.db"), host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
