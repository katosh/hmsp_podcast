#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-auth", "google-auth-oauthlib", "google-api-python-client"]
# ///
"""Upload subtitles to YouTube for a story's video.

Loads video_id from {story_dir}/upload/result.json. Transcript from
{story_dir}/narration/subtitles.srt.

First run will open a browser for OAuth authorization (youtube.force-ssl
scope). The token is saved to captions.token for reuse.

Usage:
  uv run upload_captions.py stories/salon
"""

import json
import sys
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

LANGUAGE = "en"
CAPTION_NAME = "English"
CLIENT_SECRETS = Path("~/.ssh/google_client_secrets.json").expanduser()
TOKEN_FILE = Path("captions.token")
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]


def get_credentials() -> Credentials:
    """Load or create OAuth2 credentials with youtube.force-ssl scope."""
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        if creds.expired and creds.refresh_token:
            try:
                print("Refreshing access token...")
                creds.refresh(Request())
                print("  Token refreshed.")
            except Exception as e:
                print(f"  Refresh failed ({e}). Re-authorizing...")
                creds = None

    if not creds or not creds.valid:
        print("Opening browser for YouTube authorization...")
        print("(Grant access to manage captions)\n")
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_SECRETS), SCOPES,
        )
        creds = flow.run_local_server(port=0)
        print("  Authorization complete.")

    TOKEN_FILE.write_text(creds.to_json())
    return creds


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print("Usage: uv run upload_captions.py stories/{story}")
        sys.exit(1)

    story_dir = Path(args[0])

    # Load video ID from upload result
    result_path = story_dir / "upload" / "result.json"
    if not result_path.exists():
        print(f"Error: upload result not found: {result_path}")
        print("Run youtubeuploader first to get a video ID.")
        sys.exit(1)

    result_data = json.loads(result_path.read_text())
    video_id = result_data.get("id", "")
    if not video_id:
        print(f"Error: no video ID in {result_path}")
        sys.exit(1)

    # Find transcript
    transcript_file = story_dir / "narration" / "subtitles.srt"
    if not transcript_file.exists():
        print(f"Error: transcript not found: {transcript_file}")
        sys.exit(1)

    print(f"Video:      {video_id}")
    print(f"Transcript: {transcript_file}")
    print(f"Language:   {LANGUAGE}")
    print(f"Sync:       auto (YouTube will align text to audio)")
    print()

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "videoId": video_id,
            "language": LANGUAGE,
            "name": CAPTION_NAME,
        },
    }

    media = MediaFileUpload(str(transcript_file), mimetype="text/plain")

    print("Uploading transcript for auto-sync...", flush=True)

    response = (
        youtube.captions()
        .insert(part="snippet", body=body, media_body=media, sync=True)
        .execute()
    )

    caption_id = response["id"]
    status = response["snippet"]["status"]
    print(f"  \u2713 Caption ID: {caption_id}")
    print(f"  Language: {response['snippet']['language']}")
    print(f"  Status: {status}")

    if status == "failed":
        print()
        print("Auto-sync failed. Retrying without sync (upload transcript only)...")
        # Delete the failed caption
        youtube.captions().delete(id=caption_id).execute()
        # Re-upload without sync
        media = MediaFileUpload(str(transcript_file), mimetype="text/plain")
        response = (
            youtube.captions()
            .insert(part="snippet", body=body, media_body=media, sync=False)
            .execute()
        )
        print(f"  \u2713 Caption ID: {response['id']}")
        print(f"  Status: {response['snippet']['status']}")
        print()
        print("Transcript uploaded without auto-sync timing.")
        print("To sync manually: YouTube Studio \u2192 Subtitles \u2192 Edit \u2192 Auto-sync")
    else:
        print()
        print("YouTube will auto-sync the text to the audio.")

    print("Check subtitle status at:")
    print(f"  https://studio.youtube.com/video/{video_id}/translations")


if __name__ == "__main__":
    main()
