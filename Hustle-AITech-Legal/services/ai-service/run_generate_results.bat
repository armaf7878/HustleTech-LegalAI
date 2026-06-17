@echo off
REM Run this file from: C:\R2AI\Hustle-AITech-Legal\services\ai-service
REM Make sure FastAPI is running at http://127.0.0.1:8001 and Qdrant is running.

set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo [ERROR] Python virtual environment not found: %PYTHON%
  exit /b 1
)

"%PYTHON%" make_results_from_api.py ^
  --input R2AIStage1DATA.json ^
  --api-base http://127.0.0.1:8001 ^
  --output results_app_finetuned_v1.json ^
  --zip submission_app_finetuned_v1.zip ^
  --search-mode dense_rerank ^
  --top-k 80 ^
  --min-final-k 1 ^
  --max-final-k 4 ^
  --relative-threshold 0.95 ^
  --absolute-min-score 0.45 ^
  --rerank-top-n 10 ^
  --rerank-weight 0.035 ^
  --timeout 1800 ^
  --resume
if errorlevel 1 goto :error

"%PYTHON%" validate_submission.py ^
  --results results_app_finetuned_v1.json ^
  --questions R2AIStage1DATA.json ^
  --zip submission_app_finetuned_v1.zip
if errorlevel 1 goto :error

echo [DONE] submission_app_finetuned_v1.zip is ready.
pause
exit /b 0

:error
echo [ERROR] Submission generation failed.
pause
exit /b 1
