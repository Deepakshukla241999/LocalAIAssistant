import os
import os
import sqlite3

from fastapi.testclient import TestClient

import config
import memory_manager
import server
from rag import retriever


def create_memory_db(db_path):
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT,
                fact TEXT,
                embedding TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def test_parse_csv_env_reads_csv_values(monkeypatch):
    monkeypatch.setenv('LOCALAI_ALLOWED_ORIGINS', 'http://localhost:5173, http://127.0.0.1:5173')
    values = config.parse_csv_env('LOCALAI_ALLOWED_ORIGINS', ['http://localhost:3000'])
    assert values == ['http://localhost:5173', 'http://127.0.0.1:5173']


def test_load_dotenv_reads_project_env(tmp_path, monkeypatch):
    env_file = tmp_path / '.env'
    env_file.write_text('LOCALAI_PORT=9000\nLOCALAI_MODEL=demo-model\n', encoding='utf-8')

    monkeypatch.delenv('LOCALAI_PORT', raising=False)
    monkeypatch.delenv('LOCALAI_MODEL', raising=False)

    config.load_dotenv(str(env_file))

    assert os.environ['LOCALAI_PORT'] == '9000'
    assert os.environ['LOCALAI_MODEL'] == 'demo-model'


def test_retriever_prefers_relevant_document_chunks(tmp_path, monkeypatch):
    db_path = tmp_path / 'memory.db'
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute('CREATE TABLE document_chunks (id INTEGER PRIMARY KEY AUTOINCREMENT, document_title TEXT, chunk_text TEXT, embedding TEXT)')
        conn.execute(
            'INSERT INTO document_chunks (document_title, chunk_text, embedding) VALUES (?, ?, ?)',
            ('RelevantPaper', 'Quantum computing uses qubits to model information.', '[1.0, 0.0]'),
        )
        conn.execute(
            'INSERT INTO document_chunks (document_title, chunk_text, embedding) VALUES (?, ?, ?)',
            ('IrrelevantPaper', 'This article is about cooking recipes.', '[0.0, 1.0]'),
        )
        conn.commit()

    monkeypatch.setattr(retriever, 'DB_PATH', str(db_path))

    def fake_embeddings(model, prompt):
        if prompt == 'What are qubits?':
            return {'embedding': [1.0, 0.0]}
        return {'embedding': [1.0, 0.0]}

    monkeypatch.setattr(retriever.ollama, 'embeddings', fake_embeddings)

    result = retriever.retrieve_paper_context('What are qubits?', top_k=1, min_score=0.1)

    assert result['source_list'][0]['title'] == 'RelevantPaper'
    assert 'qubits' in result['context_string'].lower()


def test_process_and_save_facts_deduplicates_and_validates(tmp_path, monkeypatch):
    db_path = tmp_path / "memory.db"
    create_memory_db(str(db_path))
    monkeypatch.setattr(memory_manager, "DB_PATH", str(db_path))

    def fake_embeddings(model, prompt):
        return {"embedding": [0.1, 0.2, 0.3]}

    monkeypatch.setattr(memory_manager.ollama, "embeddings", fake_embeddings)

    def fake_extract_facts(user_message, model=None, domain=None):
        return [
            {"category": "research_area", "fact": "Formal semantics of quantum programs"},
            {"category": "research_area", "fact": "Formal semantics of quantum programs"},
            {"category": "research_interest", "fact": "What is the theory of computation?"},
        ]

    import fact_extractor

    monkeypatch.setattr(fact_extractor, "extract_facts", fake_extract_facts)

    saved = memory_manager.process_and_save_facts("My research area is formal semantics of quantum programs.")

    assert len(saved) == 1
    with sqlite3.connect(str(db_path)) as conn:
        rows = conn.execute("SELECT category, fact FROM facts").fetchall()
    assert rows == [("research_area", "Formal semantics of quantum programs")]


def test_process_and_save_facts_tracks_domain_filters(monkeypatch, tmp_path):
    db_path = tmp_path / "memory.db"
    create_memory_db(str(db_path))
    monkeypatch.setattr(memory_manager, "DB_PATH", str(db_path))

    def fake_embeddings(model, prompt):
        return {"embedding": [0.1, 0.2, 0.3]}

    monkeypatch.setattr(memory_manager.ollama, "embeddings", fake_embeddings)

    def fake_extract_facts(user_message, model=None, domain=None):
        return [{"category": "medical", "fact": "Patient has asthma"}] if domain == "healthcare" else []

    import fact_extractor

    monkeypatch.setattr(fact_extractor, "extract_facts", fake_extract_facts)

    memory_manager.process_and_save_facts("Patient has asthma", domain="healthcare")

    assert memory_manager.get_all_facts("healthcare") == [(1, "medical", "Patient has asthma")]
    assert memory_manager.get_all_facts("research") == []


def test_get_memory_filters_legacy_tables_without_domain_column(monkeypatch, tmp_path):
    db_path = tmp_path / "memory.db"
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            "CREATE TABLE facts (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, fact TEXT, embedding TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        conn.execute("INSERT INTO facts (category, fact, embedding) VALUES (?, ?, ?)", ("research_area", "Quantum computing", "[]"))
        conn.commit()

    monkeypatch.setattr(server, "DB_PATH", str(db_path))
    app = server.create_app()
    client = TestClient(app)

    response = client.get("/api/memory", params={"domain": "healthcare"})
    assert response.status_code == 200
    assert response.json()["memories"] == []

    response = client.get("/api/memory", params={"domain": "research"})
    assert response.status_code == 200
    assert response.json()["memories"][0]["fact"] == "Quantum computing"


def test_chat_endpoint_standard_mode_uses_memory_context(monkeypatch):
    app = server.create_app()
    client = TestClient(app)

    monkeypatch.setattr(server, "process_and_save_facts", lambda message, domain=None: [{"category": "project", "fact": message}])
    monkeypatch.setattr(server, "get_relevant_facts", lambda message, domain=None: "RELEVANT LONG-TERM MEMORY:\n- [project] item")

    def fake_chat(model, messages):
        assert model == "qwen2.5:7b"
        assert messages[0]["role"] == "system"
        assert "item" in messages[1]["content"]
        return {"message": {"content": "Logical answer"}}

    monkeypatch.setattr(server.ollama, "chat", fake_chat)

    response = client.post("/api/chat", json={"message": "Tell me about my project", "mode": "standard"})

    assert response.status_code == 200
    assert response.json()["reply"] == "Logical answer"
    assert response.json()["mode_used"] == "standard"


def test_chat_endpoint_paper_mode_uses_retrieval_context(monkeypatch):
    app = server.create_app()
    client = TestClient(app)

    monkeypatch.setattr(
        server,
        "retrieve_paper_context",
        lambda query, domain=None: {
            "context_string": "RESEARCH PAPER CONTEXT:\nSource: DemoPaper\nExcerpt: Qubits are fragile.",
            "source_list": [{"title": "DemoPaper", "text": "Qubits are fragile.", "score": 0.81}],
        },
    )

    def fake_chat(model, messages):
        assert model == "qwen2.5:7b"
        assert "Qubits are fragile." in messages[1]["content"]
        return {"message": {"content": "Paper-based answer"}}

    monkeypatch.setattr(server.ollama, "chat", fake_chat)

    response = client.post("/api/chat", json={"message": "What are qubits like?", "mode": "paper"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"] == "Paper-based answer"
    assert payload["sources"][0]["title"] == "DemoPaper"
