import os
import shutil
import sqlite3
from datetime import datetime

import ollama
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import ALLOWED_ORIGINS, API_HOST, API_PORT, DB_PATH, DOCUMENTS_DIR, OLLAMA_MODEL, get_domain_profile
from documents.chunker import chunk_text
from documents.loader import extract_text_from_pdf
from memory_manager import ensure_facts_schema, get_relevant_facts, process_and_save_facts
from rag.retriever import retrieve_paper_context
from rag.vector_store import add_document_chunks, delete_document_by_title, init_vector_store


def ensure_chat_history_schema(conn: sqlite3.Connection):
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            domain TEXT DEFAULT 'research'
        )
        """
    )
    columns = [row[1] for row in cursor.execute("PRAGMA table_info(messages)").fetchall()]
    if "domain" not in columns:
        cursor.execute("ALTER TABLE messages ADD COLUMN domain TEXT DEFAULT 'research'")
    conn.commit()


def save_chat_message(role: str, content: str, domain: str = "research"):
    with sqlite3.connect(DB_PATH) as conn:
        ensure_chat_history_schema(conn)
        conn.execute(
            "INSERT INTO messages (role, content, timestamp, domain) VALUES (?, ?, ?, ?)",
            (role, content, datetime.now().isoformat(), (domain or "research").strip().lower()),
        )
        conn.commit()


def load_chat_history(domain: str | None = None) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        ensure_chat_history_schema(conn)
        if domain is not None:
            selected_domain = domain.strip().lower()
            rows = conn.execute(
                "SELECT role, content FROM messages WHERE domain = ? ORDER BY id ASC",
                (selected_domain,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT role, content FROM messages ORDER BY id ASC",
            ).fetchall()
    return [{"role": row[0], "content": row[1]} for row in rows]


class ChatRequest(BaseModel):
    message: str
    mode: str = "standard"
    domain: str = "research"


def build_system_prompt(domain_name: str | None = None) -> str:
    profile = get_domain_profile(domain_name)
    return (
        f"You are a helpful, private local AI {profile['label']} assistant running locally "
        f"on the user's machine, fully offline. {profile['assistant_role']} "
        "Answer concisely and accurately."
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Local AI Research Assistant")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.post("/api/chat")
    async def chat_endpoint(request: ChatRequest):
        user_input = request.message
        sources_used = []
        domain_name = request.domain or "research"

        if request.mode == "paper":
            retrieval_data = retrieve_paper_context(user_input, domain=domain_name)
            paper_context = retrieval_data["context_string"]
            sources_used = retrieval_data["source_list"]
            if not paper_context.strip():
                reply = f"No papers are available for the {get_domain_profile(domain_name)['label']} domain yet."
                save_chat_message("user", user_input, domain_name)
                save_chat_message("assistant", reply, domain_name)
                return {
                    "reply": reply,
                    "mode_used": request.mode,
                    "domain_used": domain_name,
                    "sources": [],
                }
            prompt = f"{paper_context}\nAnswer this question based on the {get_domain_profile(domain_name)['label']} context: {user_input}"
        else:
            process_and_save_facts(user_input, domain=domain_name)
            long_term_context = get_relevant_facts(user_input, domain=domain_name)
            if "No highly relevant long-term memories found" in long_term_context:
                reply = f"No memories are available for the {get_domain_profile(domain_name)['label']} domain yet."
                save_chat_message("user", user_input, domain_name)
                save_chat_message("assistant", reply, domain_name)
                return {
                    "reply": reply,
                    "mode_used": request.mode,
                    "domain_used": domain_name,
                    "sources": [],
                }
            prompt = f"{long_term_context}\nUser: {user_input}"

        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {"role": "system", "content": build_system_prompt(domain_name)},
            {"role": "user", "content": prompt},
        ])
        reply = response["message"]["content"]
        save_chat_message("user", user_input, domain_name)
        save_chat_message("assistant", reply, domain_name)

        return {
            "reply": reply,
            "mode_used": request.mode,
            "domain_used": domain_name,
            "sources": sources_used,
        }

    @app.get("/api/chat/history")
    def get_chat_history(domain: str | None = None):
        try:
            return {"messages": load_chat_history(domain=domain)}
        except Exception as exc:
            return {"error": str(exc)}

    @app.delete("/api/chat/history")
    def clear_chat_history(domain: str | None = None):
        try:
            with sqlite3.connect(DB_PATH) as conn:
                ensure_chat_history_schema(conn)
                if domain is not None:
                    selected_domain = domain.strip().lower()
                    conn.execute("DELETE FROM messages WHERE domain = ?", (selected_domain,))
                    conn.commit()
                    return {"message": f"Chat history cleared for {selected_domain}."}
                conn.execute("DELETE FROM messages")
                conn.commit()
            return {"message": "Chat history cleared."}
        except Exception as exc:
            return {"error": str(exc)}

    @app.post("/api/upload")
    async def upload_pdf(file: UploadFile = File(...), domain: str = "research"):
        os.makedirs(DOCUMENTS_DIR, exist_ok=True)
        file_path = os.path.join(DOCUMENTS_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        try:
            text = extract_text_from_pdf(file_path)
            if text.startswith("Error"):
                return {"error": "Failed to read PDF"}

            chunks = chunk_text(text)
            doc_title = file.filename.replace(".pdf", "")
            add_document_chunks(doc_title, chunks, domain=domain)

            return {
                "message": f"Successfully processed and memorized {len(chunks)} chunks from {file.filename} for the {get_domain_profile(domain)['label']} domain."
            }
        except Exception as exc:
            return {"error": str(exc)}
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    @app.get("/health")
    def healthcheck():
        return {"status": "ok", "model": OLLAMA_MODEL, "database": DB_PATH}

    @app.get("/api/memory")
    def get_memory(domain: str | None = None):
        try:
            selected_domain = (domain or "research").strip().lower()
            with sqlite3.connect(DB_PATH) as conn:
                ensure_facts_schema(conn)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, category, fact, domain FROM facts WHERE domain = ? ORDER BY id DESC",
                    (selected_domain,),
                )
                rows = cursor.fetchall()

            return {"memories": [{"id": row[0], "category": row[1], "fact": row[2], "domain": row[3]} for row in rows]}
        except Exception as exc:
            return {"error": str(exc)}

    @app.delete("/api/memory/{memory_id}")
    def delete_memory(memory_id: int):
        try:
            with sqlite3.connect(DB_PATH) as conn:
                cursor = conn.cursor()
                cursor.execute("DELETE FROM facts WHERE id = ?", (memory_id,))
                conn.commit()

            return {"message": f"Memory {memory_id} deleted successfully."}
        except Exception as exc:
            return {"error": str(exc)}

    @app.get("/api/documents")
    def get_documents(domain: str | None = None):
        try:
            from rag.vector_store import list_documents_with_counts

            init_vector_store()
            return {"documents": list_documents_with_counts(domain=domain)}
        except Exception as exc:
            return {"error": str(exc)}

    @app.delete("/api/documents")
    def delete_document(title: str | None = None, domain: str | None = None):
        try:
            if not title:
                return {"error": "Document title is required."}

            removed_count = delete_document_by_title(title, domain=domain)
            return {
                "message": f"Document '{title}' deleted successfully." if removed_count else f"No document named '{title}' was found.",
                "removed_count": removed_count,
            }
        except Exception as exc:
            return {"error": str(exc)}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)
