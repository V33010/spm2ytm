from unittest.mock import MagicMock, patch

import pytest

from spm2ytm.clients.yt_client import search_video_ytdlp
from spm2ytm.core.create import sanitize_cookies


def test_search_video_ytdlp_returns_first_id():
    mock_ydl = MagicMock()
    mock_ydl.__enter__.return_value.extract_info.return_value = {
        "entries": [{"id": "dQw4w9WgXcQ"}]
    }

    with patch("spm2ytm.clients.yt_client.YoutubeDL", return_value=mock_ydl):
        assert search_video_ytdlp("Never Gonna Give You Up - Rick Astley") == "dQw4w9WgXcQ"


def test_search_video_ytdlp_handles_empty_results():
    mock_ydl = MagicMock()
    mock_ydl.__enter__.return_value.extract_info.return_value = {"entries": []}

    with patch("spm2ytm.clients.yt_client.YoutubeDL", return_value=mock_ydl):
        assert search_video_ytdlp("nonexistent song") is None


def test_search_video_ytdlp_rejects_blank_query():
    with pytest.raises(ValueError):
        search_video_ytdlp("   \n\t  ")


def test_sanitize_cookies_filters_unsupported_fields():
    raw = [
        {
            "name": "SAPISID",
            "value": "abc",
            "domain": ".youtube.com",
            "path": "/",
            "secure": True,
            "httpOnly": True,
            "expiry": 1893456000.5,
            "sameSite": "unspecified",
            "hostOnly": False,
            "storeId": "0",
        },
        {
            "name": "SESSION",
            "value": "xyz",
            "domain": ".youtube.com",
            "path": "/",
            "secure": False,
            "expires": None,
        },
    ]

    cleaned = sanitize_cookies(raw)
    assert len(cleaned) == 2
    assert cleaned[0]["expires"] == 1893456000
    assert cleaned[0]["sameSite"] == "None"
    assert "hostOnly" not in cleaned[0]
    assert "storeId" not in cleaned[0]
    assert "expires" not in cleaned[1]
    assert cleaned[1]["sameSite"] == "Lax"
