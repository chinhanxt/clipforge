"""Upload finished clips to the owner's Google Drive through the Chrome window they signed into.

Chrome runs with --remote-debugging-port=DRIVE_CDP and its own profile (~/.config/clipforge-drive-chrome).
We drive drive.google.com like a person: open the target folder, New -> File upload, pick the file,
then wait until the file shows up in the folder listing. Works with the Vietnamese or English Drive UI.
"""
import re
import time
from pathlib import Path

DRIVE_CDP = "http://127.0.0.1:9560"
FOLDER_NAME = "ClipForge GTA"
STATE = Path(__file__).resolve().parents[2] / "data" / "drive_folder.txt"


class DriveError(RuntimeError):
    pass


def _page(pw):
    try:
        browser = pw.chromium.connect_over_cdp(DRIVE_CDP)
    except Exception as e:  # noqa: BLE001
        raise DriveError("Chrome Drive chưa mở (cổng 9560)") from e
    ctx = browser.contexts[0]
    for p in ctx.pages:
        if "drive.google.com" in p.url:
            return browser, p
    return browser, ctx.new_page()


def _folder_url(page):
    if STATE.exists():
        return STATE.read_text().strip()
    page.goto("https://drive.google.com/drive/my-drive", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    found = page.locator(f'[data-tooltip="{FOLDER_NAME}"], [aria-label^="{FOLDER_NAME}"]').first
    if found.count() == 0:       # create it: New -> New folder
        page.get_by_role("button", name=re.compile(r"^(New|Mới)$")).first.click()
        page.get_by_role("menuitem", name=re.compile(r"New folder|Thư mục mới")).first.click()
        box = page.locator("input[type=text]").last
        box.fill(FOLDER_NAME)
        box.press("Enter")
        page.wait_for_timeout(4000)
        found = page.locator(f'[data-tooltip="{FOLDER_NAME}"], [aria-label^="{FOLDER_NAME}"]').first
    found.dblclick()
    page.wait_for_url(re.compile(r"/folders/"), timeout=20000)
    url = page.url.split("?")[0]
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(url)
    return url


def signed_in():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser, page = _page(pw)
        ok = "accounts.google.com" not in page.url and "drive.google.com" in page.url
        return ok


def upload(path, timeout=900):
    """Upload one file into the ClipForge folder; returns the folder URL once Drive lists the file."""
    from playwright.sync_api import sync_playwright
    path = Path(path)
    with sync_playwright() as pw:
        browser, page = _page(pw)
        if "accounts.google.com" in page.url:
            raise DriveError("Chrome Drive chưa đăng nhập Google")
        url = _folder_url(page)
        if not page.url.startswith(url):
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)
        # Hand Chrome the local path: Playwright's set_files streams the bytes over CDP (times out, 50 MB cap).
        cdp, opened = page.context.new_cdp_session(page), []
        cdp.on("Page.fileChooserOpened", lambda e: opened.append(e["backendNodeId"]))
        cdp.send("Page.enable")
        cdp.send("Page.setInterceptFileChooserDialog", {"enabled": True})
        try:
            page.get_by_role("button", name=re.compile(r"^(New|Mới)$")).first.click()
            page.get_by_role("menuitem", name=re.compile(r"File upload|Tải tệp lên")).first.click()
            for _ in range(40):
                if opened:
                    break
                page.wait_for_timeout(500)
            if not opened:
                raise DriveError("Drive không mở hộp chọn file")
            cdp.send("DOM.setFileInputFiles", {"files": [str(path)], "backendNodeId": opened[0]})
        finally:
            cdp.send("Page.setInterceptFileChooserDialog", {"enabled": False})
        t0 = time.time()
        while time.time() - t0 < timeout:
            page.wait_for_timeout(3000)
            if page.locator(f'[data-tooltip*="{path.name}"], [aria-label*="{path.name}"]').count():
                busy = page.get_by_text(re.compile(r"Uploading|Đang tải lên")).count()
                if not busy:
                    return url
        raise DriveError(f"Tải {path.name} lên Drive quá {timeout}s")
