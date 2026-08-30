import sqlite3
from datetime import datetime

from ollama import chat

from config import DB_PATH, OLLAMA_MODEL
from memory_manager import (
    clear_facts,
    delete_fact,
    format_facts_for_ai,
    get_all_facts,
    get_relevant_facts,
    process_and_save_facts,
    search_facts,
    update_fact,
)
from rag.retriever import retrieve_paper_context

MODEL = OLLAMA_MODEL
DB_FILE = DB_PATH


SYSTEM_PROMPT = """
You are a helpful local AI research assistant.

You have two types of context:

1. Conversation history
2. Long-term structured memory

Use both when answering questions.

Long-term memory contains facts that should remain useful
across different conversations.

Do not claim that you do not know something if it is available
in the provided long-term memory.

Be clear about the difference between stored user facts and
your own generated information.

""" + format_facts_for_ai()





# ---------------------------------------------------------
# Database setup
# ---------------------------------------------------------

def init_database():
    connection = sqlite3.connect(DB_FILE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# ---------------------------------------------------------
# Save a message
# ---------------------------------------------------------

def save_message(role, content):
    connection = sqlite3.connect(DB_FILE)

    connection.execute(
        """
        INSERT INTO messages (role, content, timestamp)
        VALUES (?, ?, ?)
        """,
        (role, content, datetime.now().isoformat())
    )

    connection.commit()
    connection.close()


# ---------------------------------------------------------
# Load previous conversation
# ---------------------------------------------------------

def load_messages():
    connection = sqlite3.connect(DB_FILE)

    rows = connection.execute(
        """
        SELECT role, content
        FROM messages
        ORDER BY id
        """
    ).fetchall()

    connection.close()

    return [
        {
            "role": role,
            "content": content
        }
        for role, content in rows
    ]


# ---------------------------------------------------------
# Clear memory
# ---------------------------------------------------------

def clear_memory():
    connection = sqlite3.connect(DB_FILE)

    connection.execute("DELETE FROM messages")

    connection.commit()
    connection.close()


# ---------------------------------------------------------
# Main program
# ---------------------------------------------------------

init_database()

messages = load_messages()

print("=" * 60)
print("             LOCAL AI ASSISTANT")
print("=" * 60)
print(f"Model: {MODEL}")
print("Memory: PERSISTENT")
print("Streaming: ON")
print(f"Previous messages loaded: {len(messages)}")
print()
print("Commands:")
print("  clear  - Clear all saved memory")
print("  exit   - Exit the program")
print("=" * 60)
print()


while True:
    user_input = input("\nYou: ").strip()
    
    if not user_input:
        continue
        
    if user_input.lower() == "exit":
        break
        
    if user_input.lower() == "clear":
        # Clear only short-term conversation history
        messages = [] 
        print("[System] Conversation history cleared.")
        continue

    # --- NEW MEMORY COMMANDS ---
    if user_input.lower() == "memories":
        facts = get_all_facts()
        if facts:
            for f_id, cat, fact in facts:
                print(f"[{f_id}] {cat}: {fact}")
        else:
            print("No memories stored.")
        continue
        
    if user_input.lower().startswith("search memory "):
        term = user_input[14:].strip()
        results = search_facts(term)
        if results:
            for f_id, cat, fact in results:
                print(f"[{f_id}] {cat}: {fact}")
        else:
            print("No matching memories found.")
        continue
        
    if user_input.lower().startswith("delete memory "):
        try:
            mem_id = int(user_input[14:].strip())
            delete_fact(mem_id)
            print(f"[System] Deleted memory {mem_id}.")
        except ValueError:
            print("[System] Invalid ID. Use: delete memory <id>")
        continue
        
    if user_input.lower().startswith("update memory "):
        try:
            # Expected format: update memory 2: New fact text
            parts = user_input[14:].split(":", 1)
            mem_id = int(parts[0].strip())
            new_text = parts[1].strip()
            update_fact(mem_id, new_text)
            print(f"[System] Updated memory {mem_id}.")
        except (ValueError, IndexError):
            print("[System] Invalid format. Use: update memory <id>: <new text>")
        continue
        
    if user_input.lower() == "clear memories":
        clear_facts()
        print("[System] All long-term memories cleared.")
        continue

    if user_input.lower().startswith("paper "):
        question = user_input[6:].strip()
        paper_context = retrieve_paper_context(question)
        
        rag_prompt = f"{paper_context}\nAnswer the following question based on the research context above: {question}"
        
        print(f"\n[System] Querying Qwen with paper context...")
        
        # Note: Replace this single call with your existing Ollama streaming loop if preferred
        import ollama
        response = ollama.chat(model="qwen2.5:7b", messages=[{"role": "user", "content": rag_prompt}])
        print(f"\nQwen: {response['message']['content']}\n")
        continue

    # # --- STANDARD CHAT PROCESSING ---
    
    # # 1. Save any new facts silently in the background
    # process_and_save_facts(user_input)
    
    # # 2. Retrieve formatted long-term memory to inject into Qwen's context
    # long_term_context = format_facts_for_ai()
    
    # # 3. Append user message and get Qwen's response (integrate with your existing Ollama call)
    # # ... your existing ollama.chat() streaming logic goes here ...

    # --- STANDARD CHAT PROCESSING ---
    
    # 1. Save any new facts silently
    process_and_save_facts(user_input)
    
    # 2. Retrieve ONLY relevant long-term memory for the current question
    long_term_context = get_relevant_facts(user_input)
    
    # 3. Append context to Qwen's prompt (Integrate with your streaming logic)
    print(f"\n[DEBUG Context Injected]\n{long_term_context}\n")
    
    # ... your existing ollama.chat() execution ...