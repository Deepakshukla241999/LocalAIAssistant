import sqlite3
import ollama
import json

DB_PATH = r"E:\LocalAI\memory.db"

with sqlite3.connect(DB_PATH) as conn:
    cursor = conn.cursor()
    
    try:
        cursor.execute("ALTER TABLE facts ADD COLUMN embedding TEXT")
        print("[System] Added 'embedding' column to facts table.")
    except sqlite3.OperationalError:
        print("[System] Column 'embedding' already exists.")
        
    # Fetch facts that do not have an embedding yet
    cursor.execute("SELECT id, fact FROM facts WHERE embedding IS NULL")
    rows = cursor.fetchall()
    
    for row_id, fact in rows:
        # Generate the 768-dimension vector
        response = ollama.embeddings(model="nomic-embed-text", prompt=fact)
        vector = response["embedding"]
        
        # Convert the Python list to a JSON string for SQLite storage
        vector_str = json.dumps(vector)
        
        cursor.execute("UPDATE facts SET embedding = ? WHERE id = ?", (vector_str, row_id))
        print(f"[System] Backfilled vector embedding for memory ID {row_id}.")
        
    conn.commit()
    print("[System] Database migration complete.")