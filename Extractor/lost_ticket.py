
import json
from pathlib import Path

OUTPUT = Path("output")
TICKETS_DIR = OUTPUT / "tickets"
SEARCH_FILE = OUTPUT / "searchview_latest.json"

data = json.loads(SEARCH_FILE.read_text(encoding="utf-8-sig"))

expected = {}

for row in data.get("rows", []):
    pk = str(row.get("id", "")).strip()

    if not pk:
        continue

    cell = row.get("cell", [])
    ticket_number = str(cell[0]).strip() if cell else "UNKNOWN"

    expected[pk] = ticket_number

downloaded = {}
invalid_files = []
filename_mismatches = []

for file in TICKETS_DIR.glob("ticket_*.json"):

    if file.stem.endswith("_test"):
        continue

    try:
        ticket = json.loads(file.read_text(encoding="utf-8-sig"))
        pk = str(ticket.get("Pk", "")).strip()

        if not pk:
            invalid_files.append(file.name)
            continue

        downloaded[pk] = file.name

        filename_pk = file.stem.replace("ticket_", "")

        if filename_pk != pk:
            filename_mismatches.append(
                f"{file.name} -> JSON PK={pk}"
            )

    except Exception:
        invalid_files.append(file.name)


expected_set = set(expected)
downloaded_set = set(downloaded)

missing = expected_set - downloaded_set
extra = downloaded_set - expected_set

print("\n========== AUDIT REPORT ==========")
print("SearchView records:", len(expected))
print("Downloaded valid PKs:", len(downloaded))
print("Missing tickets:", len(missing))
print("Extra tickets:", len(extra))

print("\n========== MISSING TICKETS ==========")

for pk in sorted(missing):
    print(f"PK={pk} | Ticket Number={expected[pk]}")

print("\n========== EXTRA PKs ==========")

for pk in sorted(extra):
    print(pk)

print("\n========== INVALID FILES ==========")

for name in invalid_files:
    print(name)

print("\n========== FILENAME MISMATCHES ==========")

for item in filename_mismatches:
    print(item)

print("\n========== END ==========")
