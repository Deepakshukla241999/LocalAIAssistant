from ollama import chat

response = chat(
    model="qwen2.5:7b",
    messages=[
        {
            "role": "user",
            "content": "Explain quantum program semantics in 100 words."
        }
    ],
)

print("\nLOCAL AI RESPONSE:\n")
print(response.message.content)