"""Every raw file against the sha256 in its manifest."""
import hashlib, json
from pathlib import Path
RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
bad = 0; n = 0
for m in sorted(RAW.glob("*/manifest.json")):
    for name, rec in json.loads(m.read_text(encoding="utf-8")).items():
        p = m.parent / name
        n += 1
        if not p.exists():
            print("MISSING", p); bad += 1; continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h != rec["sha256"]:
            print("DIFFERS", p); bad += 1
print(n, "files,", bad, "problems")
