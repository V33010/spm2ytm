import re

from yt_dlp import YoutubeDL


def search_video_ytdlp(query: str) -> str | None:
    """
    Searches YouTube using yt-dlp and returns the first video's ID.

    Args:
        query: Non-empty search query string.

    Returns:
        video_id (str) if found, otherwise None.
    """
    cleaned_query = re.sub(r"[\x00-\x1f\x7f]+", " ", query).strip()
    if not cleaned_query:
        raise ValueError("Query must be a non-empty string.")

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": True,
        "noplaylist": True,
    }

    search_term = f"ytsearch1:{cleaned_query}"

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(search_term, download=False)

    if not info:
        return None

    entries = list(info.get("entries") or [])
    if not entries:
        return None

    first = entries[0]
    return first.get("id") if isinstance(first, dict) else None


if __name__ == "__main__":
    video_id = search_video_ytdlp("Drake Views")
    print(video_id)
