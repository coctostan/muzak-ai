#!/usr/bin/env python3
"""
Sync playlist from Google Sheet → Tidal → Home Assistant.

Reads artist/album pairs from a Google Sheet, resolves them on Tidal,
then pushes the track list to Sonos + Cambridge Audio CXN v2 via HA's REST API.

Usage:
    python sync_playlist.py              # Sync and play on all devices
    python sync_playlist.py --stop       # Stop all playback
    python sync_playlist.py --list       # Dry run
    python sync_playlist.py --sonos-only
    python sync_playlist.py --cambridge-only
    python sync_playlist.py --shuffle
"""
import argparse
import random
import sys
import time
from pathlib import Path

import requests
import yaml

from sheet_reader import read_playlist
from tidal_resolver import create_session, resolve_albums


SCRIPT_DIR = Path(__file__).parent
CONFIG_PATH = SCRIPT_DIR / "config.yaml"


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        print(f"Config not found: {CONFIG_PATH}")
        print("Copy config.example.yaml to config.yaml and fill in your values.")
        sys.exit(1)
    return yaml.safe_load(CONFIG_PATH.read_text())


class HomeAssistantClient:
    """Thin wrapper around the HA REST API."""

    def __init__(self, config: dict):
        ha = config["home_assistant"]
        self.base_url = ha["url"].rstrip("/")
        self.token = ha["token"]
        self.sonos_entity = ha["sonos_entity"]
        self.cambridge_entity = ha["cambridge_entity"]
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _post(self, path: str, data: dict = None) -> dict:
        url = f"{self.base_url}/api/{path}"
        resp = requests.post(url, json=data or {}, headers=self.headers, timeout=10)
        if resp.status_code not in (200, 201):
            print(f"  HA API error: {resp.status_code} {resp.text[:200]}")
        return resp.json() if resp.text else {}

    def _get(self, path: str) -> dict:
        url = f"{self.base_url}/api/{path}"
        resp = requests.get(url, headers=self.headers, timeout=10)
        return resp.json()

    def check_connection(self):
        """Verify HA is reachable and token works."""
        try:
            resp = requests.get(
                f"{self.base_url}/api/",
                headers=self.headers,
                timeout=5,
            )
            if resp.status_code == 200:
                print(f"[ha] Connected to Home Assistant")
                return True
            elif resp.status_code == 401:
                print(f"[ha] ERROR: Invalid token. Create one in HA → Profile → Security → Long-Lived Access Tokens")
                return False
            else:
                print(f"[ha] ERROR: Unexpected response {resp.status_code}")
                return False
        except requests.ConnectionError:
            print(f"[ha] ERROR: Can't reach HA at {self.base_url}")
            print(f"[ha] Is Home Assistant running? Start with: ./start.sh")
            return False

    def get_entity_state(self, entity_id: str) -> dict:
        """Get the current state of an entity."""
        return self._get(f"states/{entity_id}")

    def stop_all(self):
        """Stop playback on all devices."""
        self._post("services/media_player/media_stop", {
            "entity_id": [self.sonos_entity, self.cambridge_entity],
        })
        print("[ha] Stopped all playback")

    def sonos_group(self, member_entities: list[str] = None):
        """Group Sonos speakers together."""
        if member_entities:
            self._post("services/sonos/join", {
                "master": self.sonos_entity,
                "entity_id": member_entities,
            })
            print(f"[ha] Grouped Sonos: {self.sonos_entity} + {len(member_entities)} members")

    def clear_queue(self, entity_id: str):
        """Clear the media queue for a device."""
        # HA doesn't have a universal clear queue, but we can stop + set repeat off
        self._post("services/media_player/media_stop", {
            "entity_id": entity_id,
        })

    def play_media(self, entity_id: str, content_id: str, content_type: str = "music"):
        """Tell a device to play a specific media URI."""
        self._post("services/media_player/play_media", {
            "entity_id": entity_id,
            "media_content_id": content_id,
            "media_content_type": content_type,
        })

    def media_play(self, entity_id: str):
        """Resume/start playback."""
        self._post("services/media_player/media_play", {
            "entity_id": entity_id,
        })

    def set_volume(self, entity_id: str, level: float):
        """Set volume (0.0 - 1.0)."""
        self._post("services/media_player/volume_set", {
            "entity_id": entity_id,
            "volume_level": level,
        })


def play_on_sonos(ha: HomeAssistantClient, resolved_albums: list[dict]):
    """
    Queue albums on Sonos via HA.
    Uses Tidal URIs - Sonos can play these natively if Tidal is linked.
    """
    print(f"\n[sonos] Queueing {len(resolved_albums)} albums...")

    for i, album_info in enumerate(resolved_albums):
        album = album_info["tidal_album"]
        tracks = album_info["tracks"]

        for j, track in enumerate(tracks):
            # Tidal URI format that Sonos understands through HA
            tidal_uri = f"tidal://track/{track.id}"

            if i == 0 and j == 0:
                # First track: play immediately
                ha.play_media(ha.sonos_entity, tidal_uri)
                print(f"  Playing: {track.name} - {album_info['artist']}")
            else:
                # Subsequent tracks: enqueue
                # HA media_player.play_media with enqueue
                ha._post("services/media_player/play_media", {
                    "entity_id": ha.sonos_entity,
                    "media_content_id": tidal_uri,
                    "media_content_type": "music",
                    "enqueue": "add",
                })

        print(f"  Queued: {album_info['album']} ({len(tracks)} tracks)")

    print(f"[sonos] Done")


def play_on_cambridge(ha: HomeAssistantClient, resolved_albums: list[dict]):
    """
    Queue albums on CXN v2 via HA.
    The Cambridge Audio integration can accept Tidal URIs.
    """
    print(f"\n[cambridge] Queueing {len(resolved_albums)} albums...")

    for i, album_info in enumerate(resolved_albums):
        album = album_info["tidal_album"]
        tracks = album_info["tracks"]

        for j, track in enumerate(tracks):
            tidal_uri = f"tidal://track/{track.id}"

            if i == 0 and j == 0:
                ha.play_media(ha.cambridge_entity, tidal_uri)
                print(f"  Playing: {track.name} - {album_info['artist']}")
            else:
                ha._post("services/media_player/play_media", {
                    "entity_id": ha.cambridge_entity,
                    "media_content_id": tidal_uri,
                    "media_content_type": "music",
                    "enqueue": "add",
                })

        print(f"  Queued: {album_info['album']} ({len(tracks)} tracks)")

    print(f"[cambridge] Done")


def main():
    parser = argparse.ArgumentParser(description="Muzak AI - Sync & Play")
    parser.add_argument("--stop", action="store_true", help="Stop all playback")
    parser.add_argument("--list", action="store_true", help="Dry run")
    parser.add_argument("--sonos-only", action="store_true", help="Sonos only")
    parser.add_argument("--cambridge-only", action="store_true", help="CXN v2 only")
    parser.add_argument("--shuffle", action="store_true", help="Shuffle album order")
    args = parser.parse_args()

    config = load_config()
    ha = HomeAssistantClient(config)

    # Check HA connection
    if not ha.check_connection():
        sys.exit(1)

    # Stop mode
    if args.stop:
        ha.stop_all()
        return

    # Read Google Sheet
    print("=" * 50)
    print("Reading playlist from Google Sheet...")
    print("=" * 50)
    playlist = read_playlist(config)

    if not playlist:
        print("No albums found. Check your config.")
        sys.exit(1)

    print(f"\nFound {len(playlist)} albums:")
    for i, entry in enumerate(playlist, 1):
        print(f"  {i}. {entry['artist']} - {entry['album']}")

    if args.list:
        return

    # Shuffle if requested
    if args.shuffle or config.get("playback", {}).get("shuffle_albums", False):
        random.shuffle(playlist)
        print("\n(Shuffled)")

    # Resolve on Tidal
    print(f"\n{'=' * 50}")
    print("Resolving albums on Tidal...")
    print("=" * 50)
    tidal_session = create_session(config)
    resolved = resolve_albums(tidal_session, playlist)

    if not resolved:
        print("No albums resolved on Tidal.")
        sys.exit(1)

    total_tracks = sum(len(a["tracks"]) for a in resolved)
    print(f"\nResolved {len(resolved)}/{len(playlist)} albums ({total_tracks} tracks)")

    # Play
    print(f"\n{'=' * 50}")
    print("Starting playback...")
    print("=" * 50)

    if not args.cambridge_only:
        play_on_sonos(ha, resolved)

    if not args.sonos_only:
        play_on_cambridge(ha, resolved)

    print(f"\n{'=' * 50}")
    print(f"Playing {len(resolved)} albums ({total_tracks} tracks)")
    print(f"Stop with: ./sync_and_play.sh --stop")
    print("=" * 50)


if __name__ == "__main__":
    main()
