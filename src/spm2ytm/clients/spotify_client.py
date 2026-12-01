import logging
import os

import spotipy
from spotipy.cache_handler import CacheFileHandler
from spotipy.exceptions import SpotifyException
from spotipy.oauth2 import SpotifyOAuth

from spm2ytm.utils import extract_playlist_id

logger = logging.getLogger(__name__)


class SpotifyClient:
    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        logger.info("Initializing Spotify client...")

        if "localhost" in redirect_uri:
            logger.warning(
                "Spotify deprecated 'http://localhost' redirect URIs; "
                "use a loopback IP such as 'http://127.0.0.1:8888/callback' instead."
            )

        cache_path = os.path.join(os.path.expanduser("~"), ".cache_spotify")
        cache_handler = CacheFileHandler(cache_path=cache_path)

        self.oauth = SpotifyOAuth(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri,
            scope="user-library-read playlist-read-private playlist-read-collaborative",
            cache_handler=cache_handler,
            show_dialog=True,
            open_browser=False,
        )

        self._ensure_authenticated()
        self.sp = spotipy.Spotify(auth_manager=self.oauth)

        logger.info("Spotify client initialized.")

    def _ensure_authenticated(self) -> str:
        """Retrieve or refresh a cached Spotify token, prompting manually if needed."""
        token_info = self.oauth.get_cached_token()
        if token_info and token_info.get("access_token"):
            return token_info["access_token"]

        auth_url = self.oauth.get_authorize_url()
        print("\nPlease open this URL in your browser and authorize:")
        print(auth_url)
        print(
            "\nAfter redirect, copy the full URL you were redirected to and paste here."
        )
        response = input("Enter the full redirect URL: ").strip()

        code = self.oauth.parse_response_code(response)
        token = self.oauth.get_access_token(code, as_dict=False)
        return token

    @staticmethod
    def _extract_track_entry(entry: dict) -> dict | None:
        """Extract normalized title/artist from a playlist or saved-track item.

        Handles both the February 2026 Web API 'item' field and the legacy 'track' field.
        """
        track = entry.get("item") or entry.get("track")
        if not track or not track.get("name"):
            return None

        artists = track.get("artists") or []
        artist_name = artists[0].get("name", "") if artists else ""
        return {
            "title": track["name"],
            "artist": artist_name,
        }

    def get_liked_songs(self) -> list[dict]:
        """Fetch all liked songs."""
        logger.info("Fetching liked songs...")

        tracks = []
        results = self.sp.current_user_saved_tracks()

        while results:
            for entry in results.get("items", []):
                parsed = self._extract_track_entry(entry)
                if parsed:
                    tracks.append(parsed)

            results = self.sp.next(results) if results.get("next") else None

        logger.info(f"Fetched {len(tracks)} liked songs.")
        return tracks

    def get_playlist_tracks(self, playlist_url: str) -> list[dict]:
        """Fetch tracks from a given playlist link, URI, or ID."""
        logger.info(f"Fetching Spotify playlist: {playlist_url}")

        playlist_id = extract_playlist_id(playlist_url)
        try:
            results = self.sp.playlist_items(playlist_id)
        except SpotifyException as exc:
            if exc.http_status == 403:
                raise PermissionError(
                    "Spotify returned 403 Forbidden for this playlist. Under Spotify's "
                    "February 2026 Web API Dev Mode rules, playlist items can only be "
                    "read for playlists you own or collaborate on (and the app owner "
                    "must have an active Spotify Premium subscription)."
                ) from exc
            raise

        tracks = []
        while results:
            for entry in results.get("items", []):
                parsed = self._extract_track_entry(entry)
                if parsed:
                    tracks.append(parsed)

            results = self.sp.next(results) if results.get("next") else None

        logger.info(f"Fetched {len(tracks)} tracks from playlist.")
        return tracks
