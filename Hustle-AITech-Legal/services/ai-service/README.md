# R2AI Stage 1 Submission Tools

## Files

- `make_results_from_api.py`: calls your local `/api/retrieve` and creates `results.json` + `submission.zip`.
- `validate_submission.py`: validates output format and zip structure.
- `run_generate_results.bat`: Windows one-click command using your chosen retrieval config.

## Required local setup

Run these commands inside:

```txt
C:\R2AI\Hustle-AITech-Legal\services\ai-service
```

Make sure:

```txt
1. Qdrant is running.
2. FastAPI AI service is running at http://127.0.0.1:8001.
3. R2AIStage1DATA.json is copied into this folder.
4. make_results_from_api.py and validate_submission.py are copied into this folder.
```

Install requests if missing:

```bash
pip install requests
```

## Start FastAPI

```bash
uvicorn app.main:app --reload --port 8001
```

## Generate results

```bash
python make_results_from_api.py ^
  --input R2AIStage1DATA.json ^
  --api-base http://127.0.0.1:8001 ^
  --output results.json ^
  --zip submission.zip ^
  --top-k 50 ^
  --min-final-k 1 ^
  --max-final-k 5 ^
  --relative-threshold 0.95 ^
  --absolute-min-score 0.45 ^
  --timeout 120 ^
  --resume
```

## Validate

```bash
python validate_submission.py --results results.json --questions R2AIStage1DATA.json --zip submission.zip
```

## Test with only 5 questions first

```bash
python make_results_from_api.py --input R2AIStage1DATA.json --limit 5 --resume
```

Then inspect `results.json`.

## Final output

Submit:

```txt
submission.zip
```

The zip must contain exactly:

```txt
results.json
```

at the root, not inside a folder.
