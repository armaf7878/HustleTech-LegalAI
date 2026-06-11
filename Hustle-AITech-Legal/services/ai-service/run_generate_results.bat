@echo off
REM Run this file from: C:\R2AI\Hustle-AITech-Legal\services\ai-service
REM Make sure FastAPI is running at http://127.0.0.1:8001 and Qdrant is running.

python make_results_from_api.py ^
  --input R2AIStage1DATA.json ^
  --api-base http://127.0.0.1:8001 ^
  --output results.json ^
  --zip submission.zip ^
  --search-mode hybrid ^
  --top-k 100 ^
  --bm25-top-k 20 ^
  --min-final-k 1 ^
  --max-final-k 5 ^
  --relative-threshold 0.95 ^
  --absolute-min-score 0.0 ^
  --dense-weight 0.95 ^
  --bm25-weight 0.05 ^
  --rrf-k 60

python validate_submission.py --results results.json --questions R2AIStage1DATA.json --zip submission.zip

pause
  