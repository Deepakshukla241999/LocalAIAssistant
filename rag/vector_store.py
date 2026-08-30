import json
import sqlite3

import ollama

from config import DB_PATH, EMBEDDING_MODEL


def init_vector_store():
    """Creates the table for storing research paper chunks."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_title TEXT,
                chunk_text TEXT,
                embedding TEXT,
                domain TEXT DEFAULT 'research'
            )
            """
        )
        columns = [row[1] for row in cursor.execute("PRAGMA table_info(document_chunks)").fetchall()]
        if "domain" not in columns:
            cursor.execute("ALTER TABLE document_chunks ADD COLUMN domain TEXT DEFAULT 'research'")
        conn.commit()


def add_document_chunks(title: str, chunks: list[str], domain: str = "research"):
    """Embeds and saves document chunks into the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        selected_domain = (domain or "research").strip().lower()

        for i, chunk in enumerate(chunks):
            print(f"Embedding chunk {i + 1}/{len(chunks)}...")
            response = ollama.embeddings(model=EMBEDDING_MODEL, prompt=chunk)
            vector_str = json.dumps(response["embedding"])

            cursor.execute(
                "INSERT INTO document_chunks (document_title, chunk_text, embedding, domain) VALUES (?, ?, ?, ?)",
                (title, chunk, vector_str, selected_domain),
            )
        conn.commit()
        print(f"[System] Successfully saved {len(chunks)} chunks for '{title}' in '{selected_domain}'.")


def list_documents_with_counts(domain: str | None = None) -> list[dict]:
    """Return document names with chunk counts for the UI and API."""
    selected_domain = (domain or "research").strip().lower()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        if domain is not None:
            cursor.execute(
                """
                SELECT document_title, COUNT(*) AS chunk_count
                FROM document_chunks
                WHERE domain = ?
                GROUP BY document_title
                ORDER BY document_title ASC
                """,
                (selected_domain,),
            )
        else:
            cursor.execute(
                """
                SELECT document_title, COUNT(*) AS chunk_count
                FROM document_chunks
                GROUP BY document_title
                ORDER BY document_title ASC
                """
            )
        rows = cursor.fetchall()

    return [{"title": row[0], "chunk_count": row[1], "domain": selected_domain} for row in rows]


def delete_document_by_title(title: str, domain: str | None = None) -> int:
    """Delete all chunks for one document title within the selected domain."""
    selected_domain = (domain or "research").strip().lower()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        if domain is not None:
            cursor.execute(
                "DELETE FROM document_chunks WHERE document_title = ? AND domain = ?",
                (title, selected_domain),
            )
        else:
            cursor.execute("DELETE FROM document_chunks WHERE document_title = ?", (title,))
        conn.commit()
        return cursor.rowcount


if __name__ == "__main__":
    init_vector_store()
    print("[System] Vector store initialized.")