import json
import math
import re
import sqlite3

import ollama

from config import DB_PATH, EMBEDDING_MODEL


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    dot_product = sum(a * b for a, b in zip(v1, v2))
    magnitude = math.sqrt(sum(a * a for a in v1)) * math.sqrt(sum(b * b for b in v2))
    return dot_product / magnitude if magnitude else 0.0


def lexical_overlap_score(query: str, text: str) -> float:
    query_terms = {token for token in re.findall(r"[a-z0-9]+", query.lower()) if len(token) > 2}
    text_terms = {token for token in re.findall(r"[a-z0-9]+", text.lower()) if len(token) > 2}

    if not query_terms or not text_terms:
        return 0.0

    return len(query_terms & text_terms) / len(query_terms | text_terms)


def combined_relevance_score(query_vector: list[float], chunk_vector: list[float], query: str, text: str) -> float:
    semantic_score = cosine_similarity(query_vector, chunk_vector)
    lexical_score = lexical_overlap_score(query, text)

    text_length = max(len(text), 1)
    length_factor = 1.0 if text_length <= 500 else max(0.35, 1.0 - ((text_length - 500) / 2500))
    return (semantic_score * 0.75) + (lexical_score * 0.25) * length_factor


def retrieve_paper_context(query: str, top_k: int = 3, min_score: float = 0.15, domain: str | None = None) -> dict:
    response = ollama.embeddings(model=EMBEDDING_MODEL, prompt=query)
    query_vector = response["embedding"]
    selected_domain = (domain or "research").strip().lower()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        if domain is not None:
            cursor.execute(
                "SELECT document_title, chunk_text, embedding FROM document_chunks WHERE domain = ?",
                (selected_domain,),
            )
        else:
            cursor.execute("SELECT document_title, chunk_text, embedding FROM document_chunks")
        rows = cursor.fetchall()

    if not rows:
        return {"context_string": "", "source_list": []}

    scored_chunks = []
    for title, text, emb_str in rows:
        if not title or not text or not emb_str:
            continue

        chunk_vector = json.loads(emb_str)
        score = combined_relevance_score(query_vector, chunk_vector, query, text)
        scored_chunks.append((score, title, text))

    if not scored_chunks:
        return {"context_string": "", "source_list": []}

    scored_chunks.sort(key=lambda x: x[0], reverse=True)
    selected_chunks = [entry for entry in scored_chunks if entry[0] >= min_score][:top_k]
    if not selected_chunks:
        selected_chunks = scored_chunks[:top_k]

    context = "RESEARCH PAPER CONTEXT:\n"
    source_list = []
    seen_titles = set()

    for score, title, text in selected_chunks:
        if title in seen_titles:
            continue
        seen_titles.add(title)

        context += f"Source: {title}\nExcerpt: {text}\n\n"
        source_list.append({"title": title, "text": text, "score": round(score, 4)})

    return {"context_string": context, "source_list": source_list}