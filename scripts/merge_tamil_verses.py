#!/usr/bin/env python3
"""Merge the curated Tamil verse sources into the Android asset with strict validation."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT / "appdata" / "verses_ta.json"
SUPPLEMENT = ROOT / "appdata" / "verses_ta_additional.json"
TARGET = ROOT / "WordOfGod" / "app" / "src" / "main" / "assets" / "verses_ta.json"

def read(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise SystemExit(f"{path}: expected a JSON array")
    return data

merged = []
seen = {}
for source in (PRIMARY, SUPPLEMENT):
    for item in read(source):
        required = ("book", "bookTa", "chapter", "verse", "text")
        if any(k not in item for k in required):
            raise SystemExit(f"Missing required fields in {source}: {item}")
        key = (item["book"], int(item["chapter"]), int(item["verse"]))
        if not str(item["text"]).strip():
            raise SystemExit(f"Empty verse text: {key}")
        if key in seen:
            if seen[key]["text"].strip() != item["text"].strip():
                raise SystemExit(f"Conflicting duplicate verse: {key}")
            continue
        normalized = dict(item)
        normalized["chapter"] = int(item["chapter"])
        normalized["verse"] = int(item["verse"])
        normalized.setdefault("topic", "general")
        seen[key] = normalized
        merged.append(normalized)

if len(merged) > 250:
    raise SystemExit(f"Refusing to bundle {len(merged)} verses; app policy limit is 250.")
TARGET.parent.mkdir(parents=True, exist_ok=True)
TARGET.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Validated and bundled {len(merged)} unique Tamil verses into {TARGET}")
