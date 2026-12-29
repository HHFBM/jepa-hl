"""Fetch the exact 11M-ACT assets listed in the frozen experiment manifest."""
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
COMMIT = "8533bf30343477ed0408229fa8af19685395bbd8"
BASE = f"https://raw.githubusercontent.com/rippuzzle/11M-ACT/{COMMIT}/sim/"


def fetch(item):
    name, expected = item
    path = ROOT / name
    if not path.resolve().is_relative_to(ROOT / "scene"):
        raise ValueError(name)
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"{name} differs from the archived version. Back up your changes first.")
        return "verified " + name
    url = BASE + name.removeprefix("scene/")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = response.read()
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected contents from {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as target:
        target.write(data)
    return "fetched and verified " + name


def main():
    manifest = json.loads((ROOT / "heldout/manifest.json").read_text(encoding="utf8"))
    items = [(n, sha) for n, sha in manifest["files"].items() if n.startswith("scene/")]
    with ThreadPoolExecutor(4) as pool:
        for message in pool.map(fetch, items):
            print(message)


if __name__ == "__main__":
    main()
