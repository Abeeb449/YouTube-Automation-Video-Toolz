"""Optional YouTube upload (video + thumbnail + captions) via the YouTube Data API v3.

One-time setup (see README "YouTube upload"):
  1. Create an OAuth client (type "Desktop app") in Google Cloud Console and enable
     "YouTube Data API v3". Download the client JSON.
  2. On your own computer run:  python -m ytauto youtube-auth --client-secrets client.json
  3. Save the printed YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN as GitHub secrets.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .utils import YtautoError, log, warn

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]


def authorize(client_secrets: str) -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline", open_browser=True)
    data = json.loads(Path(client_secrets).read_text())
    info = data.get("installed") or data.get("web") or {}
    print("\nAdd these as GitHub repository secrets (Settings → Secrets and variables → Actions):\n")
    print(f"YT_CLIENT_ID={info.get('client_id')}")
    print(f"YT_CLIENT_SECRET={info.get('client_secret')}")
    print(f"YT_REFRESH_TOKEN={creds.refresh_token}")


def _service():
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise YtautoError("pip install google-api-python-client google-auth-oauthlib") from exc
    need = ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"]
    missing = [k for k in need if not os.environ.get(k)]
    if missing:
        raise YtautoError(f"Missing environment variables for YouTube upload: {', '.join(missing)}")
    creds = Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def _check_status(yt, vid: str, wanted: str) -> tuple[str, str | None]:
    """The privacy YouTube really gave the video, and the time it will go public if it is scheduled. Uploads through
    the API from a Google Cloud project that YouTube has not audited are kept private whatever was asked for; this is
    said plainly instead of being discovered later. A scheduled video is private until its time by design: it is only
    wrong when YouTube dropped the publish time."""
    items = yt.videos().list(part="status", id=vid).execute().get("items") or []
    st = (items[0].get("status") or {}) if items else {}
    got, at = st.get("privacyStatus", "unknown"), st.get("publishAt")
    kept_private = got == "private" and (wanted != "scheduled" or not at) and wanted != "private"
    if kept_private:
        warn(f"YouTube kept the video private although {wanted} was asked for. Videos uploaded through the API from a "
             "Google Cloud project that YouTube has not audited stay private; the project needs YouTube's API audit "
             "(https://support.google.com/youtube/contact/yt_api_form) before uploads can be unlisted, scheduled or public.")
    return got, at


def upload(build_dir: Path, privacy: str | None = None, publish_at: str | None = None) -> str:
    """Upload the rendered video in build_dir (its manifest.json, video, thumbnail and captions).
    publish_at (RFC 3339, e.g. 2026-12-10T15:00:00Z): the video stays private and YouTube makes it public then."""
    from googleapiclient.http import MediaFileUpload

    manifest = json.loads((build_dir / "manifest.json").read_text())
    yt_cfg = manifest.get("youtube") or {}
    yt = _service()
    status = {
        "privacyStatus": privacy or yt_cfg.get("privacy", "private"),
        "selfDeclaredMadeForKids": bool(yt_cfg.get("made_for_kids", False)),
    }
    when = publish_at or yt_cfg.get("publish_at")
    if when:
        status["privacyStatus"] = "private"
        status["publishAt"] = when
    if "synthetic_media" in yt_cfg:
        status["containsSyntheticMedia"] = bool(yt_cfg["synthetic_media"])
    body = {
        "snippet": {
            "title": manifest["title"][:100],
            "description": manifest["description"][:5000],
            "tags": manifest.get("tags", [])[:30],
            "categoryId": str(yt_cfg.get("category_id", "22")),
            "defaultLanguage": yt_cfg.get("language", "en"),
            "defaultAudioLanguage": yt_cfg.get("language", "en"),
        },
        "status": status,
    }
    video = build_dir / manifest["video"]
    log(f"Uploading {video.name} ({video.stat().st_size / 1e6:.0f} MB) as {status['privacyStatus']} …")
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(video), chunksize=16 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st:
            log(f"   upload {int(st.progress() * 100)}%")
    vid = resp["id"]
    log(f"Uploaded: https://youtu.be/{vid}")
    got, at = _check_status(yt, vid, "scheduled" if when else status["privacyStatus"])
    log(f"   YouTube status: {got}" + (f", scheduled by YouTube to go public at {at}" if at else
                                       (", NOT scheduled (YouTube dropped the publish time)" if when else "")))

    if manifest.get("thumbnail"):
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(build_dir / manifest["thumbnail"]))).execute()
            log("   thumbnail set")
        except Exception as exc:  # noqa: BLE001 — custom thumbnails need a verified channel
            warn(f"thumbnail not set (verify your channel to allow custom thumbnails): {exc}")
    if manifest.get("captions") and yt_cfg.get("upload_captions", True):
        try:
            yt.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": vid, "language": yt_cfg.get("language", "en"), "name": "English"}},
                media_body=MediaFileUpload(str(build_dir / manifest["captions"]), mimetype="application/octet-stream"),
            ).execute()
            log("   captions uploaded")
        except Exception as exc:  # noqa: BLE001
            warn(f"captions not uploaded: {exc}")
    if yt_cfg.get("playlist_id"):
        try:
            yt.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": yt_cfg["playlist_id"], "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute()
        except Exception as exc:  # noqa: BLE001
            warn(f"could not add to playlist: {exc}")
    (build_dir / "youtube.json").write_text(json.dumps({"id": vid, "url": f"https://youtu.be/{vid}", "privacy": got,
                                                        **({"publish_at": at} if at else {})}, indent=2))
    return vid


def test_upload(workdir: Path) -> str:
    """Check the YouTube keys and what YouTube does with this project's uploads, without touching a real video: a
    5-second test clip is uploaded as unlisted, its status read back, and the clip deleted again.
    Returns the privacy YouTube gave it ("unlisted" = uploads are free to be unlisted or scheduled; "private" = the
    Google Cloud project is not audited and every API upload stays private)."""
    import subprocess

    from googleapiclient.http import MediaFileUpload

    yt = _service()
    workdir.mkdir(parents=True, exist_ok=True)
    clip = workdir / "ytauto-upload-test.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=5",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=5", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(clip)], check=True)
    body = {"snippet": {"title": "ytauto upload test (deleted automatically)", "description": "Upload test.", "categoryId": "22"},
            "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False}}
    resp = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(clip), resumable=True)).execute()
    vid = resp["id"]
    log(f"Test clip uploaded (https://youtu.be/{vid}); the keys work.")
    got, _ = _check_status(yt, vid, "unlisted")
    log(f"   YouTube gave it: {got}")
    try:
        yt.videos().delete(id=vid).execute()
        log("   test clip deleted")
    except Exception as exc:  # noqa: BLE001
        warn(f"could not delete the test clip https://youtu.be/{vid}: delete it in YouTube Studio ({exc})")
    if got == "unlisted":
        log("Uploads from this project can be private, unlisted or scheduled.")
    return got
