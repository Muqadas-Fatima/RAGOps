import json
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "datasets" / "evaluation_dataset.json"
RESULTS = ROOT / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

with open(DATASET, "r", encoding="utf-8-sig") as f:
    questions = json.load(f)

def ask_api(question):
    body = json.dumps({
        "question": question,
        "top_k": 5
    }).encode("utf-8")

    request = urllib.request.Request(
        "http://localhost:8010/ask",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    start = time.time()
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read().decode("utf-8"))
    latency = time.time() - start
    return data, latency

results = []

for item in questions:
    print(f"[{item['id']}/50] {item['question']}")

    record = {
        "id": item["id"],
        "question": item["question"],
        "reference_answer": item["reference_answer"]
    }

    try:
        response, latency = ask_api(item["question"])
        answer = response.get("answer", "")
        answer_lower = answer.lower()

        facts = item["expected_facts"]
        matched = [fact for fact in facts if fact.lower() in answer_lower]

        record.update({
            "generated_answer": answer,
            "sources": response.get("sources", []),
            "retrieved_chunks": response.get("retrieved_chunks", 0),
            "latency_seconds": round(latency, 3),
            "expected_facts": facts,
            "matched_facts": matched,
            "fact_coverage": round(len(matched) / len(facts), 3) if facts else None,
            "status": "success"
        })

        print(f"    Latency: {latency:.2f}s | Fact phrase coverage: {len(matched)}/{len(facts)}")

    except Exception as e:
        record.update({
            "status": "failed",
            "error": str(e)
        })
        print(f"    FAILED: {e}")

    results.append(record)

output_file = RESULTS / "evaluation_results.json"
with open(output_file, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

successful = [r for r in results if r["status"] == "success"]
failed = len(results) - len(successful)

summary = {
    "total_questions": len(results),
    "successful": len(successful),
    "failed": failed,
    "success_rate_percent": round(len(successful) / len(results) * 100, 2),
    "average_latency_seconds": round(
        sum(r["latency_seconds"] for r in successful) / len(successful), 3
    ) if successful else None,
    "average_fact_phrase_coverage": round(
        sum(r["fact_coverage"] for r in successful) / len(successful), 3
    ) if successful else None,
    "evaluation_note": "Fact phrase coverage is a simple exact-phrase matching proxy, not a full semantic correctness or faithfulness metric."
}

with open(RESULTS / "evaluation_summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)

print("\n========== EVALUATION SUMMARY ==========")
print(json.dumps(summary, indent=2))
print("\nSaved:", output_file)
print("Saved:", RESULTS / "evaluation_summary.json")
