"""TikTok upload by driving TikTok Studio in Chrome with a saved login (one profile per account).

The user logs in once in a visible Chrome window (connect); uploads reuse that profile.
"""
import os
import time

from ..config import SECRETS

PROFILES = SECRETS / "tiktok"
SHOTS = SECRETS.parent / "logs"
UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload?from=webapp"
HEADLESS = os.environ.get("CLIPFORGE_TIKTOK_HEADLESS", "0") == "1"


class TikTokError(RuntimeError):
    pass


def _launch(pw, profile, headless):
    profile.mkdir(parents=True, exist_ok=True)
    return pw.chromium.launch_persistent_context(
        str(profile), channel="chrome", headless=headless, viewport={"width": 1280, "height": 900},
        args=["--disable-blink-features=AutomationControlled"], locale="en-US")


def _session(ctx):
    return any(c["name"] == "sessionid" and c["value"] for c in ctx.cookies("https://www.tiktok.com"))


def connect(account_id, timeout=600):
    """Open TikTok login in Chrome and wait until the user is signed in."""
    from playwright.sync_api import sync_playwright
    profile = PROFILES / account_id
    with sync_playwright() as pw:
        ctx = _launch(pw, profile, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://www.tiktok.com/login", wait_until="domcontentloaded")
        end = time.time() + timeout
        while time.time() < end and not _session(ctx):
            time.sleep(2)
        if not _session(ctx):
            ctx.close()
            raise TikTokError("Hết thời gian chờ đăng nhập TikTok.")
        handle = name = ""
        try:
            r = ctx.request.get("https://www.tiktok.com/passport/web/account/info/")
            data = (r.json() or {}).get("data") or {}
            handle, name = data.get("username", ""), data.get("screen_name", "") or data.get("username", "")
        except Exception:  # noqa: BLE001 - the handle is cosmetic
            pass
        ctx.close()
    return {"name": name or "TikTok", "handle": f"@{handle}" if handle else "", "data": {"profile": str(profile)}}


def upload(account, file, caption, timeout=900):
    """Upload and post one video. Returns the profile URL (TikTok does not show the video id right away)."""
    from playwright.sync_api import TimeoutError as PWTimeout, sync_playwright
    profile = PROFILES / account["id"]
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        ctx = _launch(pw, profile, headless=HEADLESS)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            if not _session(ctx):
                raise TikTokError("Phiên TikTok đã hết, hãy kết nối lại tài khoản.")
            page.goto(UPLOAD_URL, wait_until="domcontentloaded")
            page.locator('input[type="file"]').first.set_input_files(str(file), timeout=60_000)
            editor = page.locator('div[contenteditable="true"]').first
            editor.wait_for(state="visible", timeout=120_000)
            editor.click()
            page.keyboard.press("Control+A")
            page.keyboard.press("Delete")
            for part in (caption or "").split(" "):
                page.keyboard.type(part + " ", delay=15)
                if part.startswith("#"):
                    page.wait_for_timeout(600)
                    page.keyboard.press("Escape")
            post = page.locator('button[data-e2e="post_video_button"]')
            if post.count() == 0:
                post = page.get_by_role("button", name="Post", exact=True)
            end = time.time() + timeout
            while time.time() < end:
                if post.first.is_enabled() and post.first.get_attribute("aria-disabled") != "true" \
                        and post.first.get_attribute("data-disabled") != "true":
                    break
                page.wait_for_timeout(2000)
            else:
                raise TikTokError("Tải video lên TikTok quá lâu.")
            post.first.click()
            try:  # "Continue to post?" / "Post now" confirmation shows up for some accounts
                page.get_by_role("button", name="Post now").click(timeout=6000)
            except PWTimeout:
                pass
            page.wait_for_url("**/tiktokstudio/content**", timeout=180_000)
            handle = (account.get("handle") or "").lstrip("@")
            return f"https://www.tiktok.com/@{handle}" if handle else "https://www.tiktok.com/tiktokstudio/content"
        except Exception:
            try:
                page.screenshot(path=str(SHOTS / f"tiktok-fail-{int(time.time())}.png"), full_page=True)
            except Exception:  # noqa: BLE001
                pass
            raise
        finally:
            ctx.close()
