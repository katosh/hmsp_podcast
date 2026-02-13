#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["google-auth", "google-auth-oauthlib", "google-api-python-client"]
# ///
"""Upload story text as auto-sync subtitles to YouTube.

YouTube's auto-sync matches plain transcript text to the audio timeline
automatically — no timestamps needed.

First run will open a browser for OAuth authorization (youtube.force-ssl
scope). The token is saved to captions.token for reuse.

Usage:
  uv run upload_captions.py
"""

import json
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

VIDEO_ID = "e_n8nLSyluk"
LANGUAGE = "en"
CAPTION_NAME = "English"

TRANSCRIPT_FILE = Path("/Users/dotto/Projects/english/story3_subtitles.txt")
CLIENT_SECRETS = Path("/Users/dotto/.ssh/google_client_secrets.json")
TOKEN_FILE = Path("/Users/dotto/Projects/english/captions.token")

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]


def get_credentials() -> Credentials:
    """Load or create OAuth2 credentials with youtube.force-ssl scope.

    Uses a separate token file from youtubeuploader's request.token since
    that token was granted with youtube.upload scope only.
    """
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

    # Save for reuse (google's JSON format for from_authorized_user_file)
    TOKEN_FILE.write_text(creds.to_json())
    return creds


def main():
    if not TRANSCRIPT_FILE.exists():
        print(f"Error: transcript not found: {TRANSCRIPT_FILE}")
        return

    print(f"Video:      {VIDEO_ID}")
    print(f"Transcript: {TRANSCRIPT_FILE}")
    print(f"Language:   {LANGUAGE}")
    print(f"Sync:       auto (YouTube will align text to audio)")
    print()

    creds = get_credentials()
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "videoId": VIDEO_ID,
            "language": LANGUAGE,
            "name": CAPTION_NAME,
        },
    }

    media = MediaFileUpload(str(TRANSCRIPT_FILE), mimetype="text/plain")

    print("Uploading transcript for auto-sync...", flush=True)

    response = (
        youtube.captions()
        .insert(part="snippet", body=body, media_body=media, sync=True)
        .execute()
    )

    caption_id = response["id"]
    status = response["snippet"]["status"]
    print(f"  ✓ Caption ID: {caption_id}")
    print(f"  Language: {response['snippet']['language']}")
    print(f"  Status: {status}")

    if status == "failed":
        print()
        print("Auto-sync failed. Retrying without sync (upload transcript only)...")
        # Delete the failed caption
        youtube.captions().delete(id=caption_id).execute()
        # Re-upload without sync
        media = MediaFileUpload(str(TRANSCRIPT_FILE), mimetype="text/plain")
        response = (
            youtube.captions()
            .insert(part="snippet", body=body, media_body=media, sync=False)
            .execute()
        )
        print(f"  ✓ Caption ID: {response['id']}")
        print(f"  Status: {response['snippet']['status']}")
        print()
        print("Transcript uploaded without auto-sync timing.")
        print("To sync manually: YouTube Studio → Subtitles → Edit → Auto-sync")
    else:
        print()
        print("YouTube will auto-sync the text to the audio.")

    print("Check subtitle status at:")
    print(f"  https://studio.youtube.com/video/{VIDEO_ID}/translations")


if __name__ == "__main__":
    main()
