"""Fail if the README results table does not match reports/metrics.md exactly."""
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
readme = (root / "README.md").read_text(encoding="utf-8")
metrics = (root / "reports/metrics.md").read_text(encoding="utf-8")
block = re.search(r"<!-- results:start -->(.*?)<!-- results:end -->", readme, re.DOTALL)
rows = [line for line in block.group(1).splitlines() if line.startswith("|")] if block else []
missing = [line for line in rows if line not in metrics]
if not rows or missing:
    sys.exit(f"README and metrics.md differ: {missing or 'no results table'}")
print(f"OK: {len(rows)} table lines match")
