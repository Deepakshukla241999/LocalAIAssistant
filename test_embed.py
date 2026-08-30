import ollama

text = "Type systems for quantum programming languages"

# Generate the vector embedding
response = ollama.embeddings(model="nomic-embed-text", prompt=text)
vector = response["embedding"]

print(f"Text: {text}")
print(f"Vector dimensions: {len(vector)}")
print(f"First 5 numbers: {vector[:5]}")