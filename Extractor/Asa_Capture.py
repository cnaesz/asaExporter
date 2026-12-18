
import json
from pathlib import Path
from urllib.parse import parse_qs

from playwright.sync_api import sync_playwright

ASA_URL = "https://asa.tci.ir/tec/"

OUTPUT_DIR = Path("output")
SEARCHVIEW_FILE = OUTPUT_DIR / "searchview_latest.json"
TEMPLATE_FILE = OUTPUT_DIR / "refresh_request_sample.txt"

PROFILE_DIR = Path("chrome_profile")


def save_searchview(response):
    try:
        body = response.body()

        if not body:
            return

        data = json.loads(body.decode("utf-8-sig"))
        rows = data.get("rows", [])

        if not isinstance(rows, list) or not rows:
            return

        new_count = len(rows)

        old_count = 0

        if SEARCHVIEW_FILE.exists():
            try:
                old_data = json.loads(
                    SEARCHVIEW_FILE.read_text(encoding="utf-8-sig")
                )
                old_count = len(old_data.get("rows", []))
            except Exception:
                pass

        if new_count < old_count:
            print(
                f"[SEARCHVIEW SKIPPED] "
                f"{new_count} rows; existing file has {old_count}"
            )
            return

        SEARCHVIEW_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        unique_ids = {
            str(row.get("id"))
            for row in rows
            if row.get("id")
        }

        print("\n[SEARCHVIEW SAVED]")
        print("Records:", data.get("records"))
        print("Rows:", new_count)
        print("Unique PKs:", len(unique_ids))
        print("File:", SEARCHVIEW_FILE)

    except Exception as error:
        print("[SEARCHVIEW ERROR]", error)


def save_refresh_template(request):
    try:
        post_data = request.post_data

        if not post_data:
            return

        form = parse_qs(post_data, keep_blank_values=True)

        if "DATA" not in form or "pk" not in form:
            print("[REFRESH SKIPPED] Required fields not found")
            return

        payload = json.loads(form["DATA"][0])

        if not payload.get("Pk"):
            return

        TEMPLATE_FILE.write_text(
            post_data,
            encoding="utf-8"
        )

        print("\n[REFRESH TEMPLATE SAVED]")
        print("PK:", payload.get("Pk"))
        print("File:", TEMPLATE_FILE)

    except Exception as error:
        print("[REFRESH ERROR]", error)


def attach_page(page):
    def on_response(response):
        if "Searchview.ashx" in response.url:
            save_searchview(response)

    def on_request(request):
        if (
            "Entity/Refresh.ashx" in request.url
            and request.method.upper() == "POST"
        ):
            save_refresh_template(request)

    page.on("response", on_response)
    page.on("request", on_request)


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    PROFILE_DIR.mkdir(exist_ok=True)

    print("ASA CAPTURE TOOL")
    print("================")

    with sync_playwright() as p:

        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR.resolve()),
            channel="chrome",
            headless=False,
        )

        attached_pages = set()

        def register_page(page):
            if page not in attached_pages:
                attached_pages.add(page)
                attach_page(page)

        for page in context.pages:
            register_page(page)

        context.on("page", register_page)

        if not context.pages:
            page = context.new_page()
        else:
            page = context.pages[0]

        try:
            page.goto(ASA_URL)

            print("\n1. وارد ASA شو.")
            print("2. بعد از ورود، صفحه فهرست تیکت‌ها را باز کن.")
            print("3. سپس یکی از تیکت‌ها را باز کن تا جزئیاتش لود شود.")
            print("4. در پایان به این پنجره برگرد و Ctrl+C بزن.")

            while True:
                page.wait_for_timeout(500)

        except KeyboardInterrupt:
            print("\n\nCapture stopped.")

        finally:
            try:
                context.close()
            except Exception:
                pass

    print("\n========== CAPTURE REPORT ==========")
    print("SearchView exists:", SEARCHVIEW_FILE.exists())
    print("Refresh template exists:", TEMPLATE_FILE.exists())


if __name__ == "__main__":
    main()
