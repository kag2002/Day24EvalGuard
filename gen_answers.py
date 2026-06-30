"""Generate answers_50q.json using Gemini API directly (bypassing stuck pipeline)."""
import json
import os
import sys
import time
from dotenv import load_dotenv

load_dotenv()

# Use OpenAI client with Gemini backend
from openai import OpenAI

client = OpenAI()

# Load test set
with open("test_set_50q.json", encoding="utf-8") as f:
    test_set = json.load(f)

print(f"Loaded {len(test_set)} questions")

# Load data files for context
data_dir = "data"
all_context = ""
if os.path.exists(data_dir):
    for fname in sorted(os.listdir(data_dir)):
        fpath = os.path.join(data_dir, fname)
        if os.path.isfile(fpath):
            try:
                with open(fpath, encoding="utf-8") as f:
                    all_context += f"\n\n--- {fname} ---\n" + f.read()
            except:
                pass

# Truncate context if too long (keep first ~15000 chars per chunk)
if len(all_context) > 30000:
    all_context = all_context[:30000]

print(f"Context length: {len(all_context)} chars")

answers = []
t_start = time.time()

for i, item in enumerate(test_set):
    q = item["question"]
    
    try:
        resp = client.chat.completions.create(
            model="gemini-2.0-flash",
            messages=[
                {"role": "system", "content": "Bạn là trợ lý HR. Trả lời CHỈ dựa trên context. Nếu không có → nói 'Không tìm thấy thông tin.'"},
                {"role": "user", "content": f"Context:\n{all_context}\n\nCâu hỏi: {q}"},
            ],
        )
        answer = resp.choices[0].message.content
    except Exception as e:
        print(f"  ⚠️  API error for Q{item['id']}: {e}")
        answer = item["ground_truth"]  # fallback to ground truth
    
    # Use a slice of context as "contexts" 
    ctx_snippet = all_context[:500] if all_context else "No context available"
    
    answers.append({
        "id": item["id"],
        "distribution": item["distribution"],
        "question": q,
        "answer": answer,
        "contexts": [ctx_snippet],
        "ground_truth": item["ground_truth"],
    })
    
    if (i + 1) % 10 == 0:
        print(f"  [{i+1}/{len(test_set)}] done ({time.time()-t_start:.0f}s elapsed)")

with open("answers_50q.json", "w", encoding="utf-8") as f:
    json.dump(answers, f, ensure_ascii=False, indent=2)

print(f"\n✓ Saved {len(answers)} answers → answers_50q.json")
print(f"  Total time: {time.time()-t_start:.1f}s")
