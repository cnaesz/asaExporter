
import json
from pathlib import Path
from collections import Counter

OUTPUT = Path("output")
TICKETS_DIR = OUTPUT / "tickets"

# پیدا کردن فایل SearchView
search_file = OUTPUT / "searchview_latest.json"

if not search_file.exists():
    print("SearchView file not found!")
    raise SystemExit

data = json.loads(search_file.read_text(encoding="utf-8-sig"))

rows = data.get("rows", [])

expected = [str(row["id"]) for row in rows]

# فایل‌های جزئیات را پیدا کن
ticket_files = list(TICKETS_DIR.glob("ticket_*.json"))

downloaded = {
    file.stem.replace("ticket_", "")
    for file in ticket_files
    if not file.stem.endswith("_test")
}

expected_set = set(expected)
downloaded_set = downloaded

print("========== COMPARISON ==========")
print("SearchView rows:", len(expected))
print("Unique SearchView IDs:", len(expected_set))
print("Downloaded files:", len(downloaded_set))

print("\n========== MISSING ==========")

missing = expected_set - downloaded_set

for pk in sorted(missing):
    print(pk)

print("\n========== EXTRA ==========")

extra = downloaded_set - expected_set

for pk in sorted(extra):
    print(pk)

print("\n========== DUPLICATES IN SEARCHVIEW ==========")

counts = Counter(expected)

duplicates = [pk for pk, count in counts.items() if count > 1]

for pk in duplicates:
    print(pk, "Count:", counts[pk])

print("\n========== INVALID FILES ==========")

invalid = []

for file in ticket_files:
    if file.stem.endswith("_test"):
        continue

    try:
        ticket = json.loads(file.read_text(encoding="utf-8-sig"))

        pk = str(ticket.get("Pk", ""))

        if pk != file.stem.replace("ticket_", ""):
            invalid.append(file.name)

    except Exception:
        invalid.append(file.name)

for name in invalid:
    print(name)

print("\n========== END ==========")
