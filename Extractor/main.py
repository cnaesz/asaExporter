
import json
import time
from pathlib import Path
from urllib.parse import parse_qs

from playwright.sync_api import sync_playwright

ASA_URL = "https://asa.tci.ir/tec/"
REFRESH_URL = (
    "https://asa.tci.ir/tec/"
    "AjaxServices/Entity/Refresh.ashx"
)

PROFILE_DIR = Path("chrome_profile")
OUTPUT_DIR = Path("output")
TICKETS_DIR = OUTPUT_DIR / "tickets"

SEARCHVIEW_FILE = OUTPUT_DIR / "searchview_latest.json"
TEMPLATE_FILE = OUTPUT_DIR / "refresh_request_sample.txt"

DELAY_SECONDS = 0.7
MAX_RETRIES = 2


def load_ticket_ids():
    data = json.loads(SEARCHVIEW_FILE.read_text(encoding="utf-8"))

    ticket_ids = []

    for row in data.get("rows", []):
        pk = row.get("id")

        if pk:
            ticket_ids.append(str(pk))

    # Remove duplicates while preserving order
    return list(dict.fromkeys(ticket_ids))


def load_template():
    raw = TEMPLATE_FILE.read_text(encoding="utf-8")

    form = parse_qs(raw, keep_blank_values=True)

    if "DATA" not in form:
        raise ValueError("DATA field not found in request template")

    return json.loads(form["DATA"][0])


def build_payload(template, pk):
    payload = json.loads(json.dumps(template))

    payload["Name"] = (
        "Wendia.Common.ServiceDesk.Case, "
        f"Wendia.Common (ID=,PK={pk})"
    )

    payload["Pk"] = pk
    payload["AttachmentFolder"] = pk

    return payload


def save_ticket(result, pk):
    filename = TICKETS_DIR / f"ticket_{pk}.json"

    filename.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def fetch_ticket(context, template, pk):
    payload = build_payload(template, pk)

    headers = {
        "X-Requested-With": "XMLHttpRequest",
        "Origin": "https://asa.tci.ir",
        "Referer": (
            "https://asa.tci.ir/tec/"
            f"Detail.aspx?viewid=Case&pk={pk}"
            "&typeviewid=Case_Incident"
        ),
    }

    for attempt in range(1, MAX_RETRIES + 2):

        try:
            response = context.request.post(
                REFRESH_URL,
                form={
                    "DATA": json.dumps(
                        payload,
                        ensure_ascii=False,
                        separators=(",", ":")
                    ),
                    "pk": pk,
                },
                headers=headers,
                timeout=30000,
            )

            if response.status != 200:
                print(
                    f"[HTTP ERROR] PK={pk} "
                    f"Status={response.status}"
                )

                if response.status < 500:
                    return False

                continue

            result = json.loads(
                response.body().decode("utf-8-sig")
            )

            returned_pk = str(result.get("Pk", ""))

            if returned_pk != pk:
                print(
                    f"[PK MISMATCH] Expected={pk}, "
                    f"Received={returned_pk}"
                )
                return False

            save_ticket(result, pk)

            ticket_number = (
                result.get("Properties", {}).get("Id", "?")
            )

            print(
                f"[SUCCESS] PK={pk} | "
                f"Ticket={ticket_number}"
            )

            return True

        except Exception as error:
            print(
                f"[ATTEMPT {attempt}] "
                f"PK={pk} | {error}"
            )

            if attempt <= MAX_RETRIES:
                time.sleep(2)

    return False


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    TICKETS_DIR.mkdir(exist_ok=True)
    PROFILE_DIR.mkdir(exist_ok=True)

    if not SEARCHVIEW_FILE.exists():
        print("[ERROR] searchview_latest.json not found")
        return

    if not TEMPLATE_FILE.exists():
        print("[ERROR] refresh_request_sample.txt not found")
        return

    ticket_ids = load_ticket_ids()
    template = load_template()

    completed = 0
    skipped = 0
    failed = []

    print("\nASA BATCH EXPORTER")
    print("-------------------------")
    print(f"Tickets found: {len(ticket_ids)}")

    with sync_playwright() as p:

        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR.resolve()),
            channel="chrome",
            headless=False,
        )

        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto(ASA_URL)

            print("\nLogin to ASA manually.")
            input("After login, press ENTER here...")

            for index, pk in enumerate(ticket_ids, start=1):

                filename = TICKETS_DIR / f"ticket_{pk}.json"

                if filename.exists():
                    skipped += 1
                    print(
                        f"[SKIPPED] {index}/{len(ticket_ids)} "
                        f"PK={pk}"
                    )
                    continue

                print(
                    f"\n[PROCESSING] {index}/{len(ticket_ids)} "
                    f"PK={pk}"
                )

                success = fetch_ticket(context, template, pk)

                if success:
                    completed += 1
                else:
                    failed.append(pk)

                time.sleep(DELAY_SECONDS)

        except KeyboardInterrupt:
            print("\n[STOPPED] Export interrupted by user.")

        finally:
            try:
                context.close()
            except Exception:
                pass

    print("\n========== REPORT ==========")
    print(f"Total tickets: {len(ticket_ids)}")
    print(f"Downloaded: {completed}")
    print(f"Already existed: {skipped}")
    print(f"Failed: {len(failed)}")

    if failed:
        failed_file = OUTPUT_DIR / "failed_tickets.txt"

        failed_file.write_text(
            "\n".join(failed),
            encoding="utf-8"
        )

        print(f"Failed IDs saved: {failed_file}")


if __name__ == "__main__":
    main()
