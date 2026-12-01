import logging

from spm2ytm.clients.spotify_client import SpotifyClient
from spm2ytm.utils import clean_string, save_list_to_file

logger = logging.getLogger(__name__)


def extract_liked_songs_to_text(client: SpotifyClient, output_path: str) -> list[str]:
    logger.info("Extracting liked songs...")

    tracks = client.get_liked_songs()

    cleaned = [
        q
        for t in tracks
        if (q := clean_string(f"{t['title']} {t['artist']}"))
    ]

    save_list_to_file(cleaned, output_path)
    logger.info(f"Saved liked songs to: {output_path}")

    return cleaned


def extract_playlist_to_text(
    client: SpotifyClient, playlist_url: str, output_path: str
) -> list[str]:
    logger.info(f"Extracting playlist → text for {playlist_url}")

    tracks = client.get_playlist_tracks(playlist_url)

    cleaned = [
        q
        for t in tracks
        if (q := clean_string(f"{t['title']} {t['artist']}"))
    ]

    save_list_to_file(cleaned, output_path)
    logger.info(f"Saved playlist songs to: {output_path}")

    return cleaned
