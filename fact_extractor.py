import json

import ollama

from config import OLLAMA_MODEL, get_domain_profile


def build_extraction_system_prompt(domain_name: str | None = None) -> str:
    profile = get_domain_profile(domain_name)
    categories = ", ".join(f'"{category}"' for category in profile["categories"])
    domain_label = profile["label"]

    return f"""You are a precise fact extraction engine for a {domain_label} domain.
Extract ATOMIC, independent facts from the user's input.
If a sentence contains multiple concepts (e.g., A, B, and C), split them into separate, individual facts.

CRITICAL RULES:
1. ONLY extract declarative statements of fact, background, preferences, or domain details.
2. IGNORE questions, greetings, and conversational filler. If the user asks a question, return an empty list: {{"facts": []}}
3. Stay faithful to the domain-specific meaning. If the user is discussing {domain_label.lower()} details, reflect that in the categories and facts.

You MUST output a JSON object containing a single key "facts" which holds a list of objects.

Categories: {categories}.

EXAMPLE OUTPUT:
{{
  "facts": [
    {{"category": "{profile['categories'][0]}", "fact": "Example domain fact"}}
  ]
}}
"""


def extract_facts(user_input: str, model: str | None = None, domain: str | None = None) -> list[dict]:
    response = ollama.chat(
        model=model or OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": build_extraction_system_prompt(domain)},
            {"role": "user", "content": f"Extract atomic facts from this input:\n\n{user_input}"}
        ],
        format="json",
        options={"temperature": 0.1}
    )

    raw_output = response["message"]["content"].strip()
    
    if raw_output.startswith("```"):
        raw_output = raw_output.replace("```json", "").replace("```", "").strip()
        
    try:
        data = json.loads(raw_output)
        validated_facts = []
        
        # Safely handle different JSON structures Qwen might generate
        if isinstance(data, dict) and "facts" in data:
            items = data["facts"]
        elif isinstance(data, dict) and "category" in data and "fact" in data:
            items = [data] # Wrapped a single object in a list
        elif isinstance(data, list):
            items = data
        else:
            items = []

        for item in items:
            if isinstance(item, dict) and "category" in item and "fact" in item:
                category = str(item["category"]).strip().lower()
                fact = str(item["fact"]).strip()
                if fact:
                    validated_facts.append({"category": category, "fact": fact})
                        
        return validated_facts

    except Exception as e:
        print(f"\n[DEBUG] Parse Error: {e}")
        print(f"[DEBUG] Raw Output:\n{raw_output}\n")
        return []