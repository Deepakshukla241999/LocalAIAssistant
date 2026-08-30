# Local AI Research Assistant

A local-first AI assistant for research, document understanding, long-term memory, and domain-specific knowledge workflows. The project is designed to run fully on your machine using local Ollama models and a lightweight web interface.

## Features

- Local-only AI workflow
 - Runs fully on the user’s machine.
 - Does not depend on cloud-based inference for core functionality.

- Domain-aware assistant profiles
 - Research, healthcare, legal, finance, support, and custom modes.
 - Memory and document retrieval are scoped to the selected domain.

- Long-term memory system
 - Stores user-specific facts in SQLite.
 - Validates and deduplicates facts to keep memory useful and clean.
 - Retrieves the most relevant memories for follow-up questions.

- PDF and document processing
 - Upload PDF files for local extraction.
 - Break documents into chunks for retrieval and indexing.
 - Query the uploaded content in a paper-aware RAG workflow.

- Domain-specific paper retrieval
 - Shows only the relevant document context for the selected domain.
 - Returns empty-state guidance when a domain has no memories or uploaded papers yet.

- Frontend dashboard
 - Chat view, memory panel, and document library in one UI.
 - Domain selector and memory badges for clarity.

- Easy local configuration
 - Env-based setup through `.env` files.
 - Simple backend and frontend startup flow.

## Technology Stack

- Backend: Python, FastAPI, SQLite, Ollama
- Frontend: React + Vite
- Retrieval: semantic embeddings + lexical relevance scoring
- Storage: local SQLite database for memory and vector metadata

## Current Setup

- Operating system: Windows
- Project directory: `E:\LocalAI`
- Python: 3.13+
- Local model: `qwen2.5:7b`
- Embedding model: `nomic-embed-text`
- GPU target: RTX 3050 6 GB

## Quick Start

1. Copy `.env.example` to `.env` and adjust values if needed.
2. Start the app from the project root without manually activating a virtual environment:

```powershell
pwsh ./start_localai.ps1
```

This script creates `.venv` automatically when needed and installs the Python dependencies from `requirements.txt` before launching the backend and frontend.

3. If you want to run the backend directly instead, you can still use the project environment or a system Python once dependencies are installed:

```powershell
python server.py
```

4. Start the frontend from the frontend folder if you only want the UI:

```powershell
cd frontend
npm install
npm run dev
```

5. Open the frontend at:

- http://localhost:5173

5. Check the backend health endpoint:

```powershell
curl http://localhost:8000/health
```

## Recommended Local Model

For the current machine profile, the best practical default is:

```env
LOCALAI_CHAT_MODEL=qwen2.5:7b
LOCALAI_EMBEDDING_MODEL=nomic-embed-text
```

This model is a strong balance of quality, stability, and hardware compatibility for a local 6 GB VRAM setup.

## Application Workflow

1. Select a domain from the dropdown.
2. Start chatting with the assistant.
3. The assistant stores important facts in that domain’s memory store.
4. Upload related PDFs for that domain.
5. Ask questions about the uploaded documents or your stored memory.
6. The system retrieves the most relevant context from the chosen domain only.

## Future Scope / Scalability Roadmap

### 1. More advanced memory intelligence
- Add importance scoring and memory decay policies.
- Support conflict detection between old and new facts.
- Let users review, edit, or delete memory manually.
- Add summary-based memory compression for long-running usage.

### 2. Deeper domain customization
- Allow users to create custom domain templates with their own prompt style and categories.
- Add domain-specific extraction rules for legal, healthcare, academic, engineering, and business workflows.

### 3. Better document understanding
- Improve chunking for tables, graphs, and legal clauses.
- Add citation highlighting in uploaded PDFs.
- Support multi-document synthesis and comparison.

### 4. Search and analytics
- Add full-text search across domain memories and uploaded files.
- Show statistics like memory counts, document counts, and retrieval quality.
- Add conversation timelines for better traceability.

### 5. Multi-user and multi-project expansion
- Support separate user accounts and project spaces.
- Keep each project’s memory and documents isolated.
- Allow shared workspaces for teams and research groups.

### 6. Scalability improvements
- Move from SQLite to a vector database for larger-scale search.
- Add asynchronous indexing for large PDF batches.
- Add background workers for extraction and retrieval updates.

### 7. Production readiness
- Add authentication and authorization.
- Add logging, health monitoring, and admin tools.
- Support deployment in Docker or other containerized environments.

### 8. UX enhancements
- Add drag-and-drop document uploads.
- Allow “all domains” overview without losing context isolation.
- Add richer domain switching based on query intent.

## Project Goals

This project is intentionally built as a private, local AI knowledge assistant. It is already useful for research-oriented and domain-specialized workflows, and the architecture is flexible enough to grow into a more scalable personal knowledge and document assistant over time.

## Summary

The current version provides a strong local AI foundation with memory, domain scoping, and document-aware question answering. Future work should focus on richer memory intelligence, user customization, stronger document processing, and scalable infrastructure for broader real-world use.


```text
(1, user, "My research area is formal semantics of quantum programs.", ...)
(2, assistant, "...", ...)
```

The conversation survives restarting the Python program.

**Status: COMPLETE**

---

## 2B.2 Memory Manager

File:

```text
memory_manager.py
```

The Memory Manager provides a structured long-term memory layer.

The database now contains:

```text
memory.db
│
├── messages
│   ├── user
│   └── assistant
│
└── facts
    ├── research_area
    └── research_interest
```

The `facts` table stores:

```text
id
category
fact
created_at
updated_at
```

Current Memory Manager functions:

```python
init_memory_table()
add_fact()
get_all_facts()
search_facts()
delete_fact()
update_fact()
clear_facts()
format_facts_for_ai()
```

Example long-term memory:

```text
LONG-TERM MEMORY:
- [research_area] Formal semantics of quantum programs
- [research_interest] Type systems
```

The following command has been successfully tested:

```cmd
python -c "from memory_manager import *; print(format_facts_for_ai())"
```

**Status: DATABASE LAYER COMPLETE**

---

# 2B.3 Automatic Fact Extractor

File:

```text
fact_extractor.py
```

Purpose:

```text
User message
     │
     ▼
Qwen 2.5 7B
     │
     ▼
Structured JSON
     │
     ▼
Validated facts
```

The extractor has been successfully tested.

Example input:

```text
My research focuses on formal semantics of quantum programs,
type systems, and resource-aware programming models.
```

Current successful output:

```text
[
    {
        'category': 'research_area',
        'fact': 'formal semantics of quantum programs, type systems, and resource-aware programming models'
    }
]
```

## Current improvement needed

The extractor currently combines multiple independent concepts into one fact.

Desired result:

```text
research_area
    → Formal semantics of quantum programs

research_interest
    → Type systems

research_interest
    → Resource-aware programming models
```

Therefore, the next task is to improve the extraction prompt so independent facts are stored separately.

**Status: WORKING — NEEDS STRUCTURED EXTRACTION IMPROVEMENT**

---

# Current Stage 2B Architecture

```text
                         User
                          │
                          ▼
                    Python chat.py
                          │
             ┌────────────┴────────────┐
             │                         │
             ▼                         ▼
      Conversation Memory        Fact Extractor
             │                         │
             ▼                       Qwen
        messages table                 │
                                       ▼
                                Structured JSON
                                       │
                                       ▼
                                Memory Manager
                                       │
                                       ▼
                                  facts table
                                       │
             └────────────┬────────────┘
                          ▼
                        Qwen
                          │
                          ▼
                     AI Response
```

---

# Stage 2B — Remaining Work

## Step 1 — Improve fact extraction

Convert combined facts into independent structured facts.

Example:

```text
Input:
My research focuses on formal semantics of quantum programs,
type systems, and resource-aware programming models.
```

Desired:

```text
[research_area]
Formal semantics of quantum programs

[research_interest]
Type systems

[research_interest]
Resource-aware programming models
```

---

## Step 2 — Connect Fact Extractor to Memory Manager

The target pipeline is:

```text
User message
     ↓
Fact Extractor
     ↓
Validation
     ↓
Duplicate check
     ↓
Memory Manager
     ↓
SQLite
```

Qwen should propose facts, but Python should control database changes.

**Important design principle:**

> Qwen should never directly modify SQLite. Python validates and stores the extracted facts.

---

## Step 3 — Add Memory Commands

The chatbot should support:

```text
memories
```

Show all long-term facts.

```text
search memory quantum
```

Search stored facts.

```text
update memory 2: Type systems for quantum programming languages
```

Update a stored fact.

```text
delete memory 2
```

Delete one fact.

```text
clear memories
```

Delete all long-term facts.

The existing:

```text
clear
```

should remain separate and clear only conversation history.

---

# STAGE 3 — Intelligent Memory

After Stage 2B is complete, improve memory retrieval.

Current approach:

```text
memory.db
    ↓
load all facts
    ↓
Qwen
```

Target approach:

```text
User question
      ↓
Memory retrieval
      ↓
Relevant memories only
      ↓
Qwen
```

Planned capabilities:

### Relevant memory retrieval

Instead of sending every stored fact:

```text
50 facts
   ↓
retrieve relevant 3
   ↓
Qwen
```

### Duplicate detection

Prevent repeated facts:

```text
Type systems
Type systems
Type systems
```

### Fact updating

Allow an existing memory to be updated when the user's information changes.

### Memory confidence

Potential future fields:

```text
fact
confidence
source
created_at
updated_at
```

### Memory source tracking

Example:

```text
Fact:
Type systems

Source:
conversation message #42
```

---

# STAGE 4 — Document Processing

Teach the local AI to process research documents.

Target pipeline:

```text
PDF
 │
 ▼
Text extraction
 │
 ▼
Cleaning
 │
 ▼
Chunking
 │
 ▼
Metadata
```

Research documents may include:

- Research papers
- Notes
- Technical documents
- Books or book sections

Document metadata can include:

```text
title
authors
year
abstract
sections
references
```

---

# STAGE 5 — RAG / Research Knowledge

Build a retrieval-augmented generation system.

Target architecture:

```text
Research papers
       │
       ▼
    Chunks
       │
       ▼
   Embeddings
       │
       ▼
 Vector database
       │
       ▼
Relevant passages
       │
       ▼
      Qwen
       │
       ▼
Answer + sources
```

Example:

```text
User:
What approaches exist for formal semantics
of quantum programs?

        ↓

Retriever

        ↓

Relevant research papers

        ↓

Qwen

        ↓

Grounded answer + sources
```

This layer will allow the assistant to work with the user's selected research literature instead of relying only on the model's pretrained knowledge.

---

# STAGE 6 — Research Assistant Interface

Build a local web interface.

Target architecture:

```text
Browser
   │
   ▼
Web UI
   │
   ▼
Python backend
   │
   ├── Ollama
   ├── Memory
   ├── RAG
   └── Documents
```

Potential interface sections:

```text
Chat
Memory
Papers
Search
Research Notes
Citations
Settings
```

---

# STAGE 7 — Quantum Software Research Specialization

The assistant will eventually be specialized around the research areas:

1. Formal semantics of quantum and hybrid quantum-classical programs
2. Type systems and correctness-by-construction approaches
3. Resource-aware programming models
   - qubits
   - circuit depth
   - noise
   - communication
4. Software-level cost models beyond gate counts
5. Program equivalence, refinement and transformation
6. Abstractions for NISQ and post-NISQ

Target knowledge structure:

```text
Quantum Software
       │
       ├── Formal Semantics
       │
       ├── Type Systems
       │
       ├── Resource Models
       │
       ├── Program Equivalence
       │
       ├── Verification
       │
       ├── NISQ
       │
       └── Post-NISQ
```

---

# STAGE 8 — Evaluation + Optimization

The final system should be evaluated rather than judged only by whether it produces answers.

## Model performance

Measure:

```text
response latency
tokens/second
GPU utilization
VRAM usage
```

## Memory performance

Measure:

```text
fact extraction accuracy
duplicate rate
retrieval accuracy
```

## RAG performance

Measure:

```text
retrieval precision
retrieval recall
citation correctness
```

## Research assistant quality

Measure:

```text
answer quality
paper grounding
citation quality
hallucination rate
```

The system should also be optimized for the available RTX 3050 6 GB GPU.

---

# Planned Final Project Structure

We will build this gradually. We do NOT need to create every file now.

```text
E:\LocalAI
│
├── .venv\
│
├── app\
│   ├── chat.py
│   ├── config.py
│   └── prompts.py
│
├── memory\
│   ├── memory_manager.py
│   ├── fact_extractor.py
│   ├── retriever.py
│   └── memory.db
│
├── documents\
│   ├── loader.py
│   ├── parser.py
│   └── chunker.py
│
├── rag\
│   ├── embeddings.py
│   ├── vector_store.py
│   └── retriever.py
│
├── research\
│   ├── papers\
│   ├── notes\
│   └── metadata\
│
├── ui\
│   └── ...
│
└── tests\
    ├── test_memory.py
    ├── test_extraction.py
    └── test_rag.py
```

---

# Current Project Status

```text
STAGE 1
Local LLM foundation                 ✅ COMPLETE

STAGE 2A
Python + Ollama                      ✅ COMPLETE
Streaming                            ✅ COMPLETE
Conversation memory                  ✅ COMPLETE

STAGE 2B
SQLite persistent memory             ✅ COMPLETE
Memory Manager database layer        ✅ COMPLETE
Fact Extractor                       ✅ WORKING
Structured fact extraction           🟡 IN PROGRESS
Automatic saving                     ⏳
Memory search                        ⏳
Memory update                        ⏳
Memory delete                        ⏳
Memory lifecycle testing             ⏳

STAGE 3
Intelligent memory retrieval         ⏳

STAGE 4
Document processing                  ⏳

STAGE 5
RAG / research knowledge             ⏳

STAGE 6
Research assistant UI                ⏳

STAGE 7
Quantum research specialization      ⏳

STAGE 8
Evaluation + optimization            ⏳
```

---

# Next Development Session

Do not start over.

Resume at:

```text
STAGE 2B
    ↓
Improve fact extraction
    ↓
Connect extractor → Memory Manager
    ↓
Automatic SQLite storage
    ↓
Search / Update / Delete
    ↓
End-to-end memory testing
    ↓
Mark Stage 2B COMPLETE
```

The engineering approach for the project is:

```text
BUILD
  ↓
TEST
  ↓
VERIFY
  ↓
IMPROVE
  ↓
MOVE TO NEXT STAGE
```

This keeps each component independently verified before building the next layer.
