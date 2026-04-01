"""
Tidal resolver - authenticates with Tidal and resolves artist+album pairs
to Tidal album objects with full track listings.
"""
import json
from pathlib import Path

import tidalapi


TIDAL_SESSION_FILE = Path(__file__).parent / ".tidal_session.json"


def create_session(config: dict) -> tidalapi.Session:
    """
    Creates and authenticates a Tidal session.
    Uses OAuth (opens browser) or saved session token.
    """
    tidal_config = config.get("tidal", {})
    quality_map = {
        "HI_RES_LOSSLESS": tidalapi.Quality.hi_res_lossless,
        "HI_RES": tidalapi.Quality.hi_res,
        "LOSSLESS": tidalapi.Quality.lossless,
        "HIGH": tidalapi.Quality.high,
        "LOW": tidalapi.Quality.low,
    }

    quality_str = tidal_config.get("quality", "LOSSLESS")
    quality = quality_map.get(quality_str, tidalapi.Quality.lossless)

    session = tidalapi.Session()
    session.audio_quality = quality

    # Try to restore a saved session first
    if TIDAL_SESSION_FILE.exists():
        try:
            saved = json.loads(TIDAL_SESSION_FILE.read_text())
            if session.load_oauth_session(
                saved["token_type"],
                saved["access_token"],
                saved["refresh_token"],
                saved.get("expiry_time"),
            ):
                print("[tidal] Restored saved session")
                return session
        except Exception as e:
            print(f"[tidal] Saved session expired or invalid: {e}")

    # OAuth login - opens browser
    print("[tidal] Starting OAuth login (check your browser)...")
    session.login_oauth_simple()

    if session.check_login():
        # Save session for next time
        _save_session(session)
        print("[tidal] Login successful")
    else:
        raise RuntimeError("Tidal login failed")

    return session


def _save_session(session: tidalapi.Session):
    """Persist OAuth tokens so we don't re-auth every run."""
    data = {
        "token_type": session.token_type,
        "access_token": session.access_token,
        "refresh_token": session.refresh_token,
        "expiry_time": session.expiry_time.isoformat() if session.expiry_time else None,
    }
    TIDAL_SESSION_FILE.write_text(json.dumps(data, indent=2))


def resolve_albums(
    session: tidalapi.Session,
    playlist: list[dict],
) -> list[dict]:
    """
    Takes a list of {artist, album} dicts and resolves each to a Tidal album.
    Returns list of {artist, album, tidal_album, tracks} dicts.
    Skips entries that can't be found.
    """
    resolved = []

    for entry in playlist:
        artist = entry["artist"]
        album_name = entry["album"]
        query = f"{artist} {album_name}"

        print(f"[tidal] Searching: {query}")

        try:
            results = session.search(query, models=[tidalapi.album.Album], limit=5)
            albums = results.get("albums", [])

            if not albums:
                print(f"  -> NOT FOUND, skipping")
                continue

            # Pick the best match - first result is usually right
            tidal_album = albums[0]
            tracks = tidal_album.tracks()

            print(f"  -> Found: {tidal_album.name} by {tidal_album.artist.name} ({len(tracks)} tracks)")

            resolved.append({
                "artist": artist,
                "album": album_name,
                "tidal_album": tidal_album,
                "tracks": tracks,
            })

        except Exception as e:
            print(f"  -> Error searching: {e}")

    return resolved
