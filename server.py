import os
import shutil
import sqlite3

import ollama
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import ALLOWED_ORIGINS, API_HOST, API_PORT, DB_PATH, DOCUMENTS_DIR, OLLAMA_MODEL, get_domain_profile
from documents.chunker import chunk_text
from documents.loader import extract_text_from_pdf
from memory_manager import ensure_facts_schema, get_relevant_facts, process_and_save_facts
from rag.retriever import retrieve_paper_context
from rag.vector_store import add_document_chunks, init_vector_store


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
                return {
                    "reply": f"No papers are available for the {get_domain_profile(domain_name)['label']} domain yet.",
                    "mode_used": request.mode,
                    "domain_used": domain_name,
                    "sources": [],
                }
            prompt = f"{paper_context}\nAnswer this question based on the {get_domain_profile(domain_name)['label']} context: {user_input}"
        else:
            process_and_save_facts(user_input, domain=domain_name)
            long_term_context = get_relevant_facts(user_input, domain=domain_name)
            if "No highly relevant long-term memories found" in long_term_context:
                return {
                    "reply": f"No memories are available for the {get_domain_profile(domain_name)['label']} domain yet.",
                    "mode_used": request.mode,
                    "domain_used": domain_name,
                    "sources": [],
                }
            prompt = f"{long_term_context}\nUser: {user_input}"

        response = ollama.chat(model=OLLAMA_MODEL, messages=[
            {"role": "system", "content": build_system_prompt(domain_name)},
            {"role": "user", "content": prompt},
        ])

        return {
            "reply": response["message"]["content"],
            "mode_used": request.mode,
            "domain_used": domain_name,
            "sources": sources_used,
        }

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

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=API_HOST, port=API_PORT)
