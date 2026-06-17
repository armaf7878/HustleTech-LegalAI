# R2AI Legal AI Service

`app/` now uses the retrieval pipeline that produced the best verified
`app-codex` submission. The official score associated with this pipeline is:

- `ARTICLES_F2MACRO`: `0.4744`
- `ARTICLES_PRECISION`: `0.3843`
- `ARTICLES_RECALL`: `0.5540`
- `DOCS_F2MACRO`: `0.5014`

The merge preserves the existing API routes. It does not modify the official
dataset or the Qdrant collection.

## Active Pipeline

1. Encode the question with `BAAI/bge-m3`.
2. Retrieve the top `80` points from Qdrant collection
   `Dataset_Hybrid_Clean_Dedup`.
3. Deduplicate candidates by `relevant_article`.
4. Rerank the dense top `10` with the fine-tuned cross-encoder at
   `app-codex/models/mmarco_zalo_hardneg_reranker_v1`.
5. Blend scores with:
   `dense_score + 0.035 * (normalized_rerank_score - 0.5)`.
6. Select at most `5` articles using relative threshold `0.95` and absolute
   threshold `0.45`.
7. Build a short citation-clean answer. Raw article content is returned as
   evidence by `/api/answer/draft`, but is not copied into submission answers.

The old in-memory BM25, SQLite FTS, hybrid fusion, and dynamic heuristic
services were removed from the active application. Legacy request values
`hybrid`, `bm25`, `fts`, and `sparse` are still accepted by `/api/retrieve`, but
are redirected to `dense_rerank` so old clients do not fail. Their BM25-related
request fields remain in the schema only for backward compatibility.

## Routes

- `GET /api/health`
- `GET /api/search/count`
- `GET /api/search/semantic`
- `POST /api/retrieve`
- `POST /api/answer/draft`
- `POST /api/evaluation/retrieval`
- `GET /api/processed/report`
- `GET /api/processed/sample`

## Run

From this directory:

```bat
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001
```

Open `http://127.0.0.1:8001/docs` for the API schema.

The first retrieval request loads both BGE-M3 and the cross-encoder, so it is
slower than later requests.

## Official Retrieval Request

```json
{
  "question": "Câu hỏi pháp luật cần truy xuất",
  "search_mode": "dense_rerank",
  "top_k": 80,
  "min_final_k": 1,
  "max_final_k": 5,
  "relative_threshold": 0.95,
  "absolute_min_score": 0.45,
  "rerank_top_n": 10,
  "rerank_weight": 0.035
}
```

Use `search_mode=dense` only when intentionally reproducing a dense-only
baseline.

## Generate 2000 Results

Start Qdrant and the API, then run:

```bat
run_generate_results.bat
```

The command:

- reads `R2AIStage1DATA.json`;
- calls `/api/retrieve` with the official-best profile;
- saves after every completed question;
- resumes from its profile-specific result file after interruption;
- creates a flat submission zip;
- validates both the result schema and zip structure.

The batch file writes `results_app_finetuned_v1.json` and
`submission_app_finetuned_v1.zip`, avoiding accidental resume from an older
hybrid `results.json`.

Equivalent command:

```bat
.venv\Scripts\python.exe make_results_from_api.py ^
  --input R2AIStage1DATA.json ^
  --api-base http://127.0.0.1:8001 ^
  --output results_app_finetuned_v1.json ^
  --zip submission_app_finetuned_v1.zip ^
  --search-mode dense_rerank ^
  --top-k 80 ^
  --max-final-k 5 ^
  --relative-threshold 0.95 ^
  --absolute-min-score 0.45 ^
  --rerank-top-n 10 ^
  --rerank-weight 0.035 ^
  --timeout 180 ^
  --resume
```

Test a small subset first:

```bat
.venv\Scripts\python.exe make_results_from_api.py --limit 5
```

Validate an existing output:

```bat
.venv\Scripts\python.exe validate_submission.py ^
  --results results_app_finetuned_v1.json ^
  --questions R2AIStage1DATA.json ^
  --zip submission_app_finetuned_v1.zip
```

The submission zip must contain only `results.json` at its root.

## Merge Verification

- Qdrant health: `277758` points available.
- One-query parity test: `app` and `app-codex` returned the same article, dense
  score, rerank score, and final score.
- HTTP smoke test: health, count, semantic search, retrieval, legacy-mode
  redirect, answer draft, and evaluation error handling passed.
- End-to-end test: two questions generated a valid JSON file and flat zip.
- Full internal dev regression check: `26` questions, macro F2 `0.4531`,
  precision `0.3404`, recall `0.5513`, and MRR `0.4872`.

The internal score is not a prediction of the contest hidden score. The
verified official `0.4744` remains the stronger reference for this exact
retrieval profile.

## Evaluation

The local evaluation set is useful for regression detection but does not
predict the hidden contest score reliably:

```bat
curl -X POST http://127.0.0.1:8001/api/evaluation/retrieval ^
  -H "Content-Type: application/json" ^
  -d "{\"dev_file\":\"data/evaluation/retrieval_dev_full_sme_hard.json\"}"
```

Do not edit `data/Dataset_Hybrid_Clean_Dedup` or overwrite its Qdrant
collection while testing a new corpus. Use a separate directory and collection
for future dataset experiments.
