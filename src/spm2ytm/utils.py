import re
from urllib.parse import urlparse


def clean_string(text: str) -> str:
    """Normalize a song query by stripping punctuation and collapsing whitespace."""
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = text.replace("_", " ")
    return re.sub(r"\s+", " ", text).strip()


def extract_playlist_id(playlist_ref: str) -> str:
    """Extract a Spotify playlist ID from a URL, Spotify URI, or bare ID."""
    ref = playlist_ref.strip()
    if ref.startswith("spotify:"):
        parts = ref.split(":")
        return parts[-1]

    if "://" in ref:
        path = urlparse(ref).path.rstrip("/")
        return path.split("/")[-1]

    return ref.rstrip("/").split("/")[-1].split("?")[0]


def save_list_to_file(lines: list[str], file_path: str) -> None:
    with open(file_path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")
