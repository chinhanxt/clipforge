"""YouTube Shorts upload through the YouTube Data API v3 (OAuth, your own Google Cloud client)."""
import json

from ..config import SECRETS

CLIENT_SECRET = SECRETS / "youtube_client_secret.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
CATEGORY = {"gaming": "20", "sports": "17", "podcast": "22", "auto": "24"}


class YouTubeError(RuntimeError):
    pass


def connect():
    """Opens the Google consent page in the browser; returns account fields after the user approves."""
    if not CLIENT_SECRET.exists():
        raise YouTubeError(f"Thiếu {CLIENT_SECRET.name}: tạo OAuth client (Desktop app) trong Google Cloud Console, "
                           f"bật YouTube Data API v3, tải file JSON về và đặt vào {CLIENT_SECRET}")
    from google_auth_oauthlib.flow import InstalledAppFlow
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True, prompt="consent",
                                  success_message="Đã kết nối YouTube với ClipForge. Có thể đóng tab này.")
    yt = _service(creds)
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    if not items:
        raise YouTubeError("Tài khoản Google này chưa có kênh YouTube.")
    ch = items[0]
    return {"name": ch["snippet"]["title"], "handle": ch["snippet"].get("customUrl", ch["id"]),
            "data": {"token": json.loads(creds.to_json()), "channel_id": ch["id"]}}


def _service(creds):
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _creds(account):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    creds = Credentials.from_authorized_user_info(account["data"]["token"], SCOPES)
    if not creds.valid:
        creds.refresh(Request())
    return creds


def upload(account, file, title, description, mode="podcast"):
    """-> (video url, refreshed token json)."""
    from googleapiclient.http import MediaFileUpload
    creds = _creds(account)
    yt = _service(creds)
    title = (title or "Short").strip()
    if "#shorts" not in title.lower() and "#shorts" not in (description or "").lower():
        description = (description or "") + "\n#Shorts"
    body = {
        "snippet": {"title": title[:100], "description": (description or "")[:4900],
                    "categoryId": CATEGORY.get(mode, "22")},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(file), mimetype="video/mp4", resumable=True, chunksize=8 << 20))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return f"https://youtube.com/shorts/{resp['id']}", json.loads(creds.to_json())
