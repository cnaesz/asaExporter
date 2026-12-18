
import json
from pathlib import Path

OUTPUT = Path("output")
SEARCH_FILE = OUTPUT / "searchview_latest.json"

data = json.loads(SEARCH_FILE.read_text(encoding="utf-8-sig"))
rows = data.get("rows", [])

# نگاشت شناسه داخلی به شماره نمایشی
ticket_numbers = {}

for row in rows:
    pk = str(row["id"])
    number = str(row["cell"][0]).strip()
    ticket_numbers[pk] = number

renamed = 0
not_found = []

for pk, number in ticket_numbers.items():
    old_file = OUTPUT / f"ticket_{pk}.json"
    new_file = OUTPUT / f"ticket_{number}.json"

    if old_file.exists():
        if new_file.exists():
            print(f"[SKIP] Destination exists: {new_file.name}")
            continue

        old_file.rename(new_file)
        print(f"[RENAMED] {old_file.name} -> {new_file.name}")
        renamed += 1

    elif not new_file.exists():
        not_found.append((pk, number))

print("\n========== REPORT ==========")
print("SearchView rows:", len(rows))
print("Unique ticket IDs:", len(ticket_numbers))
print("Renamed:", renamed)
print("Missing files:", len(not_found))

for pk, number in not_found:
    print(f"[MISSING] Ticket No: {number} | PK: {pk}")
