"""Run dbt, then keep its results in object storage. dbt's pod, and its files with it, is deleted when it ends."""

import os
import subprocess
import sys
from pathlib import Path

STORAGE = os.environ.get("STORAGE_EMULATOR_HOST", "http://gcs:4443")

code = subprocess.run(["dbt", *sys.argv[1:]]).returncode
results = Path("target/run_results.json")
if results.exists():
    import urllib.request

    url = f"{STORAGE}/upload/storage/v1/b/dbt-results/o?uploadType=media&name={os.environ['HOSTNAME']}%2F{results.name}"
    try:
        urllib.request.urlopen(urllib.request.Request(url, results.read_bytes(), method="POST"), timeout=30)
    except OSError as error:  # A lost result must not fail the pipeline.
        print(f"could not keep {results.name}: {error}", file=sys.stderr)
sys.exit(code)
