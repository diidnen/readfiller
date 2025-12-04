from src.utils import load_mbjp

data = load_mbjp("data/readability_dataset.json")
task = next((item for item in data if item["task_id"] == "MBJP/1"), None)
original_code = task["code"]

print("Original code:")
print("="*80)
print(original_code)
print("="*80)
print(f"\nTotal length: {len(original_code)} characters")

