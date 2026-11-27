# Usage: .\make.ps1 setup | data | all | test | up | down
param([ValidateSet("setup", "data", "all", "test", "up", "down")][string]$Task = "test")
$ErrorActionPreference = "Stop"
$py = ".venv\Scripts\python.exe"
$env:MLFLOW_DISABLE_AGENT_HINT = "1"
switch ($Task) {
    "setup" { python -m pip install uv; python -m uv venv -p 3.11 .venv; python -m uv pip install -p .venv -r requirements.txt }
    "data"  { & $py scripts/download_data.py; docker compose up -d --wait db; & $py -m src.pipeline data }
    "all"   { & $py scripts/download_data.py; docker compose up -d --wait db; & $py -m src.pipeline all }
    "test"  { & $py -m pytest }
    "up"    { docker compose --profile app up --build -d }
    "down"  { docker compose --profile app --profile tracking down }
}
if ($LASTEXITCODE) { exit $LASTEXITCODE }
