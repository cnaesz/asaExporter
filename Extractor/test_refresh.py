
import json
from pathlib import Path
from urllib.parse import parse_qs

from playwright.sync_api import sync_playwright

ASA_URL = "https://asa.tci.ir/tec/"
REFRESH_URL = "https://asa.tci.ir/tec/AjaxServices/Entity/Refresh.ashx"

PROFILE_DIR = Path("chrome_profile")
OUTPUT_DIR = Path("output")

TEMPLATE_FILE = OUTPUT_DIR / "refresh_request_sample.txt"

# یک تیکت متفاوت از تیکت نمونه
TEST_PK = "143572127"


def build_payload(pk):
    raw = TEMPLATE_FILE.read_text(encoding="utf-8")

    form = parse_qs(raw, keep_blank_values=True)
    data = json.loads(form["DATA"][0])

    data["Name"] = (
        "Wendia.Common.ServiceDesk.Case, "
        f"Wendia.Common (ID=,PK={pk})"
    )

    data["Pk"] = pk
    data["AttachmentFolder"] = pk

    return data


def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR.resolve()),
            channel="chrome",
            headless=False,
        )

        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto(ASA_URL)

            print("Login to ASA manually.")
            input("After login, press ENTER here...")

            payload = build_payload(TEST_PK)

            headers = {
                "X-Requested-With": "XMLHttpRequest",
                "Origin": "https://asa.tci.ir",
                "Referer": (
                    f"https://asa.tci.ir/tec/"
                    f"Detail.aspx?viewid=Case&pk={TEST_PK}"
                    f"&typeviewid=Case_Incident"
                ),
            }

            response = context.request.post(
                REFRESH_URL,
                form={
                    "DATA": json.dumps(
                        payload,
                        ensure_ascii=False,
                        separators=(",", ":")
                    ),
                    "pk": TEST_PK,
                },
                headers=headers,
                timeout=30000,
            )

            print("\nHTTP Status:", response.status)

            body = response.body()

            if response.status != 200:
                print(body[:1000].decode("utf-8", errors="replace"))
                return

            result = json.loads(body.decode("utf-8-sig"))

            returned_pk = str(result.get("Pk", ""))

            if returned_pk != TEST_PK:
                print("[ERROR] Returned PK does not match!")
                print("Expected:", TEST_PK)
                print("Received:", returned_pk)
                print(json.dumps(result, ensure_ascii=False)[:2000])
                return

            OUTPUT_DIR.mkdir(exist_ok=True)

            filename = OUTPUT_DIR / f"ticket_{TEST_PK}_test.json"

            filename.write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            print("[SUCCESS] Ticket details received.")
            print("Ticket number:", result.get("Properties", {}).get("Id"))
            print("Saved:", filename)

        finally:
            try:
                context.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
