import os

from dotenv import load_dotenv
from ytmusicapi import OAuthCredentials, YTMusic


def main() -> None:
    load_dotenv()

    yt_client_id = os.getenv("YT_CLIENT_ID")
    yt_client_secret = os.getenv("YT_CLIENT_SECRET")
    if not yt_client_id or not yt_client_secret:
        raise ValueError("YT_CLIENT_ID and YT_CLIENT_SECRET must be set in .env")

    ytmusic = YTMusic(
        "oauth.json",
        oauth_credentials=OAuthCredentials(
            client_id=yt_client_id, client_secret=yt_client_secret
        ),
    )
    playlist_id = ytmusic.create_playlist("test", "test description")
    search_results = ytmusic.search("Oasis Wonderwall")
    ytmusic.add_playlist_items(playlist_id, [search_results[0]["videoId"]])


if __name__ == "__main__":
    main()
