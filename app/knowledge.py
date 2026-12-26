import re
import sqlite3

import numpy as np

from .config import Company

MAX_CHUNK = 1200
# Without this, keyword search ranks "how long do I have to..." by its filler words.
# shortcut: English only, add a list per language if a company needs one
STOPWORDS = set("a about am an and any are as at be been but by can could did do does for from get had has have how "
                "i if in is it its me my of on or our should so some that the their them then there they this to "
                "was we were what when where which who will with would you your".split())


def split_markdown(text: str) -> list[tuple[str, str]]:
    """Split on headings, then on paragraphs when a section is long. Returns (title, text)."""
    chunks = []
    title, lines = "", []

    def flush():
        part = ""
        for paragraph in re.split(r"\n\s*\n", "\n".join(lines).strip()):
            if part and len(part) + len(paragraph) > MAX_CHUNK:
                chunks.append((title, part))
                part = ""
            part = f"{part}\n\n{paragraph}".strip()
        if part:
            chunks.append((title, part))

    for line in text.splitlines():
        heading = re.match(r"#{1,6}\s+(.*)", line)
        if heading:
            flush()
            title, lines = heading[1].strip(), []
        else:
            lines.append(line)
    flush()
    return chunks


def _unit(vectors) -> np.ndarray:
    matrix = np.asarray(vectors, dtype=np.float32)
    return matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9)


def sync(con: sqlite3.Connection, llm, company: Company) -> None:
    """Make the index match the company's docs and approved Q&As. The caller commits."""
    wanted = {}
    for path in sorted((company.path / "docs").glob("*.md")):
        for title, text in split_markdown(path.read_text(encoding="utf-8")):
            wanted[path.name, title, text] = None
    for row in con.execute(
            "SELECT question, answer FROM reviews WHERE company = ? AND status = 'approved'", (company.id,)):
        wanted["learned", row["question"], row["answer"]] = None

    for row in con.execute("SELECT * FROM chunks WHERE company = ?", (company.id,)).fetchall():
        key = row["source"], row["title"], row["text"]
        if key in wanted and row["embed_model"] == llm.embed_model:
            del wanted[key]
        else:
            con.execute("DELETE FROM chunks WHERE id = ?", (row["id"],))
            con.execute("DELETE FROM chunks_fts WHERE rowid = ?", (row["id"],))

    if not wanted:
        return
    vectors = _unit(llm.embed([f"{title}\n{text}" for _, title, text in wanted]))
    for (source, title, text), vector in zip(wanted, vectors, strict=True):
        rowid = con.execute(
            "INSERT INTO chunks (company, source, title, text, embed_model, embedding) VALUES (?, ?, ?, ?, ?, ?)",
            (company.id, source, title, text, llm.embed_model, vector.tobytes())).lastrowid
        con.execute("INSERT INTO chunks_fts (rowid, title, text) VALUES (?, ?, ?)", (rowid, title, text))


def search(con: sqlite3.Connection, llm, company_id: str, query: str, k: int = 5) -> list[sqlite3.Row]:
    """Keyword and embedding search, merged with reciprocal rank fusion."""
    # shortcut: compares against every chunk, move to a vector index past ~50k chunks per company
    rows = con.execute("SELECT * FROM chunks WHERE company = ?", (company_id,)).fetchall()
    if not rows:
        return []
    by_id = {row["id"]: row for row in rows}

    matrix = np.stack([np.frombuffer(row["embedding"], dtype=np.float32) for row in rows])
    similarity = matrix @ _unit(llm.embed([query]))[0]
    rankings = [[rows[i]["id"] for i in np.argsort(-similarity)[:20]]]

    words = set(re.findall(r"\w+", query.lower())) - STOPWORDS
    if words:
        rankings.append([row[0] for row in con.execute(
            "SELECT chunks_fts.rowid FROM chunks_fts JOIN chunks ON chunks.id = chunks_fts.rowid "
            "WHERE chunks_fts MATCH ? AND chunks.company = ? ORDER BY bm25(chunks_fts) LIMIT 20",
            (" OR ".join(f'"{word}"' for word in words), company_id))])

    scores = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + rank)
    return [by_id[i] for i in sorted(scores, key=scores.get, reverse=True)[:k]]
