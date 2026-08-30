import json
import math
import os
import sqlite3

import ollama

from config import DB_PATH, EMBEDDING_MODEL

DEBUG_MEMORY = os.getenv("LOCALAI_DEBUG_MEMORY", "false").lower() == "true"


def ensure_facts_schema(conn: sqlite3.Connection):
    """Adds support for per-domain memory when older databases are in use."""
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='facts'")
    if cursor.fetchone() is None:
        cursor.execute(
            """
            CREATE TABLE facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                fact TEXT,
                embedding TEXT,
                domain TEXT DEFAULT 'research',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
        return

    columns = [row[1] for row in cursor.execute("PRAGMA table_info(facts)").fetchall()]
    if "domain" not in columns:
        cursor.execute("ALTER TABLE facts ADD COLUMN domain TEXT DEFAULT 'research'")
        conn.commit()


def normalize_fact_text(value: str) -> str:
    """Normalizes fact text to help detect duplicates consistently."""
    return " ".join(str(value).strip().split()).lower()


def validate_fact_candidate(fact: str) -> bool:
    """Rejects low-quality facts that are empty, too short, or likely conversational prompts."""
    if fact is None:
        return False

    text = " ".join(str(fact).strip().split())
    if len(text) < 4:
        return False

    normalized = text.lower()
    for prefix in (
        "what ",
        "when ",
        "where ",
        "why ",
        "how ",
        "who ",
        "can you ",
        "could you ",
        "do you ",
        "are you ",
        "is it ",
        "hello",
        "hi ",
        "thanks",
    ):
        if normalized.startswith(prefix):
            return False

    return True


def process_and_save_facts(user_message: str, fact_text: str | None = None, model: str | None = None, domain: str | None = None) -> list[dict]:
    """
    Extracts facts from a user message, validates them, deduplicates them,
    and stores only high-quality, unique long-term memory entries.
    """
    from fact_extractor import extract_facts

    selected_domain = (domain or "research").strip().lower()
    if selected_domain and selected_domain != "research":
        extracted = extract_facts(user_message, model=model, domain=selected_domain)
    else:
        extracted = extract_facts(user_message, model=model)
    if not extracted:
        return []

    saved_facts = []

    with sqlite3.connect(DB_PATH) as conn:
        ensure_facts_schema(conn)
        cursor = conn.cursor()
        cursor.execute("SELECT fact FROM facts WHERE domain = ?", (selected_domain,))
        existing_facts = {normalize_fact_text(row[0]) for row in cursor.fetchall()}

        for item in extracted:
            fact_text = str(item.get("fact", "")).strip()
            if not validate_fact_candidate(fact_text):
                continue

            normalized_fact = normalize_fact_text(fact_text)
            if normalized_fact in existing_facts:
                continue

            response = ollama.embeddings(model=EMBEDDING_MODEL, prompt=fact_text)
            vector_str = json.dumps(response["embedding"])

            cursor.execute(
                """
                INSERT INTO facts (category, fact, embedding, domain, created_at, updated_at)
                VALUES (?, ?, ?, ?, datetime('now'), datetime('now'))
                """,
                (item.get("category", "general"), fact_text, vector_str, selected_domain),
            )
            existing_facts.add(normalized_fact)
            saved_facts.append(item)

        conn.commit()

    return saved_facts


def get_all_facts(domain: str | None = None) -> list[tuple]:
    """Retrieves facts from the database, optionally filtered by domain."""
    with sqlite3.connect(DB_PATH) as conn:
        ensure_facts_schema(conn)
        cursor = conn.cursor()
        if domain:
            cursor.execute(
                "SELECT id, category, fact FROM facts WHERE domain = ? ORDER BY created_at ASC",
                ((domain or "research").strip().lower(),),
            )
        else:
            cursor.execute("SELECT id, category, fact FROM facts ORDER BY created_at ASC")
        return cursor.fetchall()


def format_facts_for_ai(domain: str | None = None) -> str:
    """Formats the stored database facts into a string for Qwen's context."""
    facts = get_all_facts(domain=domain)
    if not facts:
        return "No long-term memories stored."

    formatted = "LONG-TERM MEMORY:\n"
    for f_id, category, fact in facts:
        formatted += f"- [{category}] {fact}\n"
    return formatted

def search_facts(term: str, domain: str | None = None) -> list[tuple]:
    """Searches stored facts for a specific keyword, optionally within a domain."""
    with sqlite3.connect(DB_PATH) as conn:
        ensure_facts_schema(conn)
        cursor = conn.cursor()
        query = "%" + term + "%"
        if domain:
            cursor.execute(
                "SELECT id, category, fact FROM facts WHERE domain = ? AND (fact LIKE ? OR category LIKE ?) ORDER BY created_at ASC",
                ((domain or "research").strip().lower(), query, query),
            )
        else:
            cursor.execute(
                "SELECT id, category, fact FROM facts WHERE fact LIKE ? OR category LIKE ? ORDER BY created_at ASC",
                (query, query),
            )
        return cursor.fetchall()

def delete_fact(mem_id: int):
    """Deletes a specific fact by its database ID."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM facts WHERE id = ?", (mem_id,))
        conn.commit()

def update_fact(mem_id: int, new_text: str):
    """Updates the text of an existing fact."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE facts SET fact = ?, updated_at = datetime('now') WHERE id = ?", 
            (new_text, mem_id)
        )
        conn.commit()

def clear_facts():
    """Wipes the entire facts table."""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM facts")
        conn.commit()

def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Calculates the semantic distance between two vectors."""
    dot_product = sum(a * b for a, b in zip(v1, v2))
    magnitude = math.sqrt(sum(a * a for a in v1)) * math.sqrt(sum(b * b for b in v2))
    if not magnitude: 
        return 0.0
    return dot_product / magnitude

def get_relevant_facts(query: str, top_k: int = 3, threshold: float = 0.3, domain: str | None = None) -> str:
    """Embeds the user query and returns the most relevant facts, optionally within a domain."""
    response = ollama.embeddings(model=EMBEDDING_MODEL, prompt=query)
    query_vector = response["embedding"]
    selected_domain = (domain or "research").strip().lower()

    with sqlite3.connect(DB_PATH) as conn:
        ensure_facts_schema(conn)
        cursor = conn.cursor()
        if domain:
            cursor.execute(
                "SELECT id, category, fact, embedding FROM facts WHERE domain = ? AND embedding IS NOT NULL",
                (selected_domain,),
            )
        else:
            cursor.execute("SELECT id, category, fact, embedding FROM facts WHERE embedding IS NOT NULL")
        rows = cursor.fetchall()
    
    if not rows:
        return "No long-term memories stored."

    scored_facts = []
    for row in rows:
        f_id, category, fact, emb_str = row
        fact_vector = json.loads(emb_str)
        score = cosine_similarity(query_vector, fact_vector)
        scored_facts.append((score, f_id, category, fact))

    scored_facts.sort(key=lambda x: x[0], reverse=True)
    
    if DEBUG_MEMORY:
        print(f"\n[DEBUG Vector Scores for '{query}']")
        for score, f_id, category, fact in scored_facts:
            print(f"  -> Score: {score:.3f} | {fact}")

    formatted = "RELEVANT LONG-TERM MEMORY:\n"
    found_match = False
    
    for score, f_id, category, fact in scored_facts[:top_k]:
        if score >= threshold:
            formatted += f"- [{category}] {fact}\n"
            found_match = True
            
    if not found_match:
        return "No highly relevant long-term memories found for this context."
        
    return formatted