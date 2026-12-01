from unittest.mock import MagicMock

from spm2ytm.core.extract import extract_liked_songs_to_text, extract_playlist_to_text
from spm2ytm.utils import clean_string


def test_clean_string_preserves_unicode_and_strips_punctuation():
    assert clean_string("Don't Stop Me Now! — Queen") == "Don t Stop Me Now Queen"
    assert clean_string("  hello___world  ") == "hello world"
    assert clean_string("夜に駆ける - YOASOBI") == "夜に駆ける YOASOBI"


def test_extract_playlist_to_text_writes_cleaned_lines(tmp_path):
    client = MagicMock()
    client.get_playlist_tracks.return_value = [
        {"title": "Song (Remastered)", "artist": "Artist 1"},
        {"title": "!!!", "artist": ""},
    ]
    out_file = tmp_path / "out.txt"

    result = extract_playlist_to_text(client, "https://open.spotify.com/playlist/123", str(out_file))

    assert result == ["Song Remastered Artist 1"]
    assert out_file.read_text(encoding="utf-8") == "Song Remastered Artist 1\n"


def test_extract_liked_songs_to_text(tmp_path):
    client = MagicMock()
    client.get_liked_songs.return_value = [
        {"title": "Track One", "artist": "Band"},
    ]
    out_file = tmp_path / "liked.txt"

    result = extract_liked_songs_to_text(client, str(out_file))

    assert result == ["Track One Band"]
    assert out_file.read_text(encoding="utf-8") == "Track One Band\n"
