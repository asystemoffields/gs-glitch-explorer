"""Compare Zenodo metadata with the local build stamp without changing the dataset."""
import json
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent


def check_record():
    # Avoid importing the dataset pipeline and its training dependencies.
    source = (HERE / "process_data.py").read_text(encoding="utf-8")
    default = re.search(r'GS_ZENODO_RECORD",\s*"(\d+)"', source)
    record = os.environ.get("GS_ZENODO_RECORD") or (default and default.group(1))
    if not record or not record.isdecimal():
        raise ValueError("Expected a numeric Zenodo record in process_data.py")
    request = Request(f"https://zenodo.org/api/records/{record}",
                      headers={"User-Agent": "gs-glitch-explorer/1.0"})
    with urlopen(request, timeout=30) as response:
        updated = json.load(response)["updated"]
    datetime.fromisoformat(updated)  # Do not advance the stamp on an invalid response.
    state = HERE / ".zenodo_state.json"
    previous = json.loads(state.read_text(encoding="utf-8")).get(record) if state.exists() else None
    changed = previous != updated or os.environ.get("FORCE") == "true"
    print(f"Zenodo {record}: local={previous}, upstream={updated}, rebuild={changed}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write(f"changed={str(changed).lower()}\nrec={record}\nupdated={updated}\n")


if __name__ == "__main__":
    check_record()
