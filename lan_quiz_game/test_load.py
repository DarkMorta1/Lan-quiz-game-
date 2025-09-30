import json
import os

print("Current working directory:", os.getcwd())

try:
    with open("questions.json", "r", encoding="utf-8") as f:
        data = json.load(f)
        print(f"Loaded {len(data)} questions successfully.")
        print("First question (if any):", data[0] if len(data) > 0 else "No questions found")
except FileNotFoundError:
    print("Error: questions.json file not found.")
except json.JSONDecodeError as e:
    print(f"Error decoding JSON: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
