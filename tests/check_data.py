"""Checks that the published data is complete and agrees with the official list."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import clean  # noqa: E402

with open(ROOT / "data/places.csv", encoding="utf-8", newline="") as f:
    places = list(csv.DictReader(f))
errors = []
expected = {r["id"]: r for r in clean.clean(clean.load())}
seen = set()
for p in places:
    i = p["id"]
    if i in seen:
        errors.append(f"{i}: appears twice")
    seen.add(i)
    if not all(p.values()):
        errors.append(f"{i}: empty field")
    if p["precision"] not in ("exact", "street", "town"):
        errors.append(f"{i}: unknown precision {p['precision']}")
    if not (41.0 < float(p["lat"]) < 43.6 and 39.9 < float(p["lng"]) < 46.8):
        errors.append(f"{i}: position is outside Georgia")
    for w in ("შპს", "სსიპ", "ა(ა)იპ"):
        if w in p["name"]:
            errors.append(f"{i}: company prefix left in the name")
for i in expected.keys() - seen:
    errors.append(f"{i}: in the official list but missing from the site")
for i in seen - expected.keys():
    errors.append(f"{i}: on the site but not in the official list")
print("\n".join(errors) or f"OK: {len(places)} places, {sum(p['precision'] == 'exact' for p in places)} exact")
sys.exit(bool(errors))
