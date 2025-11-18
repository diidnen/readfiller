import json

def load_mbjp(path: str):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data

def load_code(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def extract_code_from_completion(text: str) -> str:
    if "```" not in text:
        return text.strip()

    parts = text.split("```")
    if len(parts) < 2:
        return text.strip()

    return parts[1].strip()