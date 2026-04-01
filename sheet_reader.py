"""
Google Sheets reader - pulls artist/album pairs from a sheet.
Uses OAuth (browser login) so no service account needed.
"""
from pathlib import Path

import gspread
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]

SCRIPT_DIR = Path(__file__).parent
TOKEN_PATH = SCRIPT_DIR / ".google_token.json"
# OAuth client credentials (download from Google Cloud Console)
CLIENT_SECRET_PATH = SCRIPT_DIR / "client_secret.json"


def _get_google_creds() -> Credentials:
    """
    Authenticate via OAuth2. Opens browser on first run,
    caches the token for subsequent runs.
    """
    creds = None

    # Try to load saved token
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    # If no valid creds, do the OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CLIENT_SECRET_PATH.exists():
                raise FileNotFoundError(
                    f"\n  Google OAuth client credentials not found.\n"
                    f"  Download from: https://console.cloud.google.com/apis/credentials\n"
                    f"  Steps:\n"
                    f"    1. Create an OAuth 2.0 Client ID (Desktop app)\n"
                    f"    2. Download the JSON\n"
                    f"    3. Save as: {CLIENT_SECRET_PATH}\n"
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET_PATH), SCOPES
            )
            creds = flow.run_local_server(port=0)

        # Save token for next time
        TOKEN_PATH.write_text(creds.to_json())
        print("[sheets] Google auth token saved")

    return creds


def read_playlist(config: dict) -> list[dict]:
    """
    Reads the Google Sheet and returns a list of {artist, album} dicts.
    Skips rows where either artist or album is empty.
    """
    sheets_config = config["google_sheets"]

    creds = _get_google_creds()
    client = gspread.authorize(creds)

    spreadsheet = client.open_by_key(sheets_config["sheet_id"])
    worksheet = spreadsheet.worksheet(sheets_config.get("worksheet", "Sheet1"))

    # Get all records using header row
    records = worksheet.get_all_records()

    artist_col = sheets_config.get("artist_column", "Artist")
    album_col = sheets_config.get("album_column", "Album")
    rank_col = sheets_config.get("rank_column", "Rank")

    playlist = []
    for row in records:
        artist = str(row.get(artist_col, "")).strip()
        album = str(row.get(album_col, "")).strip()

        if artist and album:
            # Parse rank for sorting (default to 9999 if missing/invalid)
            try:
                rank = int(row.get(rank_col, 9999))
            except (ValueError, TypeError):
                rank = 9999

            playlist.append({
                "artist": artist,
                "album": album,
                "rank": rank,
                "year": str(row.get("Year", "")).strip(),
            })

    # Sort by rank (sheet order preserved if ranks are sequential)
    playlist.sort(key=lambda x: x["rank"])

    return playlist
