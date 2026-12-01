from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def main() -> None:
    client_secret = Path("client_secret.json")
    if not client_secret.exists():
        raise FileNotFoundError(
            "client_secret.json not found in the repository root. "
            "Download your OAuth 2.0 Desktop credentials from Google Cloud Console."
        )

    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
    creds = flow.run_local_server(port=8080)

    with open("oauth.json", "w", encoding="utf-8") as f:
        f.write(creds.to_json())

    print("oauth.json created successfully!")


if __name__ == "__main__":
    main()
