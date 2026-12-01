from unittest.mock import MagicMock

import pytest

from spm2ytm.clients.spotify_client import SpotifyClient
from spm2ytm.utils import extract_playlist_id


def test_extract_playlist_id_variants():
    assert (
        extract_playlist_id("https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M?si=abc")
        == "37i9dQZF1DXcBWIGoYBM5M"
    )
    assert (
        extract_playlist_id("https://open.spotify.com/intl-en/playlist/abc123/")
        == "abc123"
    )
    assert extract_playlist_id("spotify:playlist:xyz789") == "xyz789"
    assert extract_playlist_id("rawid456") == "rawid456"


def test_extract_track_entry_supports_2026_item_and_legacy_track():
    feb_2026_entry = {
        "item": {"name": "Wonderwall", "artists": [{"name": "Oasis"}]}
    }
    legacy_entry = {
        "track": {"name": "Views", "artists": [{"name": "Drake"}]}
    }
    empty_entry = {"item": None}

    assert SpotifyClient._extract_track_entry(feb_2026_entry) == {
        "title": "Wonderwall",
        "artist": "Oasis",
    }
    assert SpotifyClient._extract_track_entry(legacy_entry) == {
        "title": "Views",
        "artist": "Drake",
    }
    assert SpotifyClient._extract_track_entry(empty_entry) is None


def test_get_playlist_tracks_paginates_feb_2026_schema():
    client = SpotifyClient.__new__(SpotifyClient)
    client.sp = MagicMock()
    page1 = {
        "items": [{"item": {"name": "Song A", "artists": [{"name": "Artist A"}]}}],
        "next": "https://api.spotify.com/v1/playlists/pl1/items?offset=1",
    }
    page2 = {
        "items": [{"item": {"name": "Song B", "artists": [{"name": "Artist B"}]}}],
        "next": None,
    }
    client.sp.playlist_items.return_value = page1
    client.sp.next.return_value = page2

    tracks = client.get_playlist_tracks("https://open.spotify.com/playlist/pl1")
    assert tracks == [
        {"title": "Song A", "artist": "Artist A"},
        {"title": "Song B", "artist": "Artist B"},
    ]
    client.sp.playlist_items.assert_called_once_with("pl1")
