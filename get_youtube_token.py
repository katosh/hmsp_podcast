#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["requests"]
# ///
"""Get a YouTube OAuth2 token for youtubeuploader.

Opens the Google consent screen in a browser, captures the redirect
on a local HTTP server, exchanges the auth code for tokens, and writes
the request.token file that youtubeuploader expects.

Usage:
  uv run get_youtube_token.py
  uv run get_youtube_token.py --secrets ~/.ssh/google_client_secrets.json
  uv run get_youtube_token.py --port 8080
"""

import http.server
import json
import sys
import threading
import urllib.parse
import webbrowser
from pathlib import Path

import requests

SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube"


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--secrets", default=str(Path.home() / ".ssh/google_client_secrets.json"))
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--output", default="request.token")
    args = parser.parse_args()

    secrets = json.loads(Path(args.secrets).read_text())
    key = list(secrets.keys())[0]
    cfg = secrets[key]
    client_id = cfg["client_id"]
    client_secret = cfg["client_secret"]
    token_uri = cfg["token_uri"]

    redirect_uri = f"http://localhost:{args.port}"

    # Build auth URL
    auth_params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
    }
    auth_url = cfg["auth_uri"] + "?" + urllib.parse.urlencode(auth_params)

    # Capture the auth code via a local HTTP server
    auth_code = None
    error = None

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            nonlocal auth_code, error
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in qs:
                auth_code = qs["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<h1>Authorization successful!</h1><p>You can close this tab.</p>")
            else:
                error = qs.get("error", ["unknown"])[0]
                self.send_response(400)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(f"<h1>Error: {error}</h1>".encode())

        def log_message(self, format, *a):
            pass  # suppress logs

    server = http.server.HTTPServer(("127.0.0.1", args.port), Handler)
    server.timeout = 120  # 2 minute timeout

    print(f"Starting callback server on port {args.port}...")
    print(f"Opening browser for Google authorization...")
    print()
    webbrowser.open(auth_url)
    print("Waiting for authorization (2 min timeout)...")

    # Handle one request
    server.handle_request()
    server.server_close()

    if error:
        print(f"Authorization error: {error}")
        sys.exit(1)
    if not auth_code:
        print("No authorization code received (timeout?)")
        sys.exit(1)

    print("Got authorization code, exchanging for tokens...")

    # Exchange code for tokens
    resp = requests.post(token_uri, data={
        "code": auth_code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    })

    if resp.status_code != 200:
        print(f"Token exchange failed ({resp.status_code}): {resp.text}")
        sys.exit(1)

    token_data = resp.json()

    # Write in the format Go's oauth2 library expects
    token_file = {
        "access_token": token_data["access_token"],
        "token_type": token_data.get("token_type", "Bearer"),
        "refresh_token": token_data.get("refresh_token", ""),
        "expiry": "",  # youtubeuploader will refresh as needed
    }

    output = Path(args.output)
    output.write_text(json.dumps(token_file, indent=2))
    print(f"\nToken written to {output}")
    print(f"  access_token:  {token_data['access_token'][:20]}...")
    print(f"  refresh_token: {'yes' if token_data.get('refresh_token') else 'no'}")
    print(f"  expires_in:    {token_data.get('expires_in', '?')}s")
    print(f"\nYou can now run youtubeuploader with: -cache {output}")


if __name__ == "__main__":
    main()
