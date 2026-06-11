from pathlib import Path
import sys
import json

CURRENT_FILE = Path(__file__).resolve()

possible_roots = []

for parent in CURRENT_FILE.parents:
    possible_roots.append(parent)

    if (parent / "src").exists():
        possible_roots.append(parent / "src")

for root in possible_roots:
    if (root / "app").exists():
        sys.path.insert(0, str(root))
        print("[PYTHONPATH ADDED]", root)
        break
else:
    print("[ERROR] Cannot find app directory")
    print("Current file:", CURRENT_FILE)
    print("Checked roots:")
    for root in possible_roots:
        print(" -", root)
    raise RuntimeError("Cannot find app directory")


from app.schemas.evaluation import RetrievalEvalRequest
from app.services.retrieval_evaluator import RetrievalEvaluator


DEV_FILE = "data/evaluation/retrieval_dev_full_sme_hard.json"

evaluator = RetrievalEvaluator()

dense_req = RetrievalEvalRequest(
    dev_file=DEV_FILE,
    search_mode="dense",
    top_k=100,
    min_final_k=1,
    max_final_k=5,
    relative_threshold=0.95,
    absolute_min_score=0.45,
    dense_weight=0.9,
    bm25_weight=0.1,
    rrf_k=60,
    use_dynamic_rule=False,
)

hybrid_req = RetrievalEvalRequest(
    dev_file=DEV_FILE,
    search_mode="hybrid",
    top_k=100,
    bm25_top_k=20,
    min_final_k=1,
    max_final_k=5,
    relative_threshold=0.95,
    absolute_min_score=0.0,
    dense_weight=0.95,
    bm25_weight=0.05,
    rrf_k=60,
    use_dynamic_rule=False,
)

dense_res = evaluator.evaluate(dense_req)
hybrid_res = evaluator.evaluate(hybrid_req)

print("DENSE:", dense_res.summary)
print("HYBRID:", hybrid_res.summary)

diffs = []

for d_case, h_case in zip(dense_res.cases, hybrid_res.cases):
    diffs.append({
        "id": d_case.id,
        "question": d_case.question,
        "dense_f2": d_case.f2,
        "hybrid_f2": h_case.f2,
        "delta": round(h_case.f2 - d_case.f2, 4),
        "gold": d_case.gold_articles,
        "dense_pred": d_case.predicted_articles,
        "hybrid_pred": h_case.predicted_articles,
        "hybrid_details": [
            {
                "rank": x.rank,
                "relevant_article": x.relevant_article,
                "sources": x.sources,
                "dense_rank": x.dense_rank,
                "bm25_rank": x.bm25_rank,
            }
            for x in h_case.predicted_details
        ],
    })

diffs = sorted(diffs, key=lambda x: x["delta"])

out = Path("data/Dataset_Hybrid_Clean_Dedup/eval/dense_vs_hybrid_diff.json")
out.parent.mkdir(parents=True, exist_ok=True)

with out.open("w", encoding="utf-8") as f:
    json.dump(diffs, f, ensure_ascii=False, indent=2)

print("Saved:", out)

print("\nWorst hybrid cases:")
for x in diffs[:10]:
    print("ID:", x["id"], "delta:", x["delta"])
    print("Q:", x["question"])
    print("Gold:", x["gold"])
    print("Dense:", x["dense_pred"])
    print("Hybrid:", x["hybrid_pred"])
    print("-" * 120)