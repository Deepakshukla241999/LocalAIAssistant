from ollama import chat

MODEL = "qwen2.5:7b"

messages = []

print("=" * 60)
print("        LOCAL AI ASSISTANT")
print("=" * 60)
print(f"Model: {MODEL}")
print("Memory: ON")
print("Streaming: ON")
print()
print("Commands:")
print("  clear  - Clear conversation memory")
print("  exit   - Exit the program")
print("=" * 60)
print()

while True:
    try:
        question = input("You: ").strip()

        if not question:
            continue

        # Exit
        if question.lower() in {"exit", "quit"}:
            print("\nGoodbye!")
            break

        # Clear conversation
        if question.lower() == "clear":
            messages = []
            print("\nConversation memory cleared.\n")
            continue

        # Add user message to memory
        messages.append({
            "role": "user",
            "content": question
        })

        print("\nAI: ", end="", flush=True)

        # Stream the response
        response = chat(
            model=MODEL,
            messages=messages,
            stream=True
        )

        full_response = ""

        for chunk in response:
            text = chunk["message"]["content"]
            print(text, end="", flush=True)
            full_response += text

        print("\n")

        # Add AI response to memory
        messages.append({
            "role": "assistant",
            "content": full_response
        })

    except KeyboardInterrupt:
        print("\n\nProgram stopped.")
        break

    except Exception as e:
        print(f"\nError: {e}\n")