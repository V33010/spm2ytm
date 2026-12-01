# spm2ytm

CLI tool to extract Spotify playlists and Liked Songs and transfer them to YouTube / YouTube Music.

## How It Works

1. **Extract (`spotipy`)**: Fetches tracks from a Spotify playlist URL/URI/ID or your Liked Songs and normalizes each entry (`<title> <artist>`) into a `.txt` file under `data/playlists/` or `data/liked_songs/`.
2. **Resolve (`yt-dlp`)**: Searches YouTube in parallel (`ytsearch1:`) for each track and writes the matched video IDs to a companion `*-ID.txt` file.
3. **Populate (`playwright`)**: Launches Chromium with your exported YouTube session cookies (`cookies.json`), opens each video's watch page, and saves it to your target YouTube playlist (skipping tracks already in the playlist).

## Requirements

- **Python** `>= 3.12`
- **[`uv`](https://docs.astral.sh/uv/)**
- **Spotify Developer App**:
  - Under Spotify's **February 2026 Web API Development Mode** rules, the app owner must have an active **Spotify Premium** subscription.
  - Playlist item reads (`GET /playlists/{id}/items`) only work for playlists you **own or collaborate on**; other playlists return `403 Forbidden`.
  - Use a loopback IP redirect URI such as `http://127.0.0.1:8888/callback` (Spotify deprecated `http://localhost` redirect URIs).
- **YouTube Browser Cookies (`cookies.json`)** exported from a logged-in YouTube session.
- **Pre-existing YouTube Playlist**: Create the destination playlist on YouTube before running the transfer.

## Setup

1. **Install dependencies and Playwright's Chromium binary**:

   ```bash
   uv lock --upgrade
   uv sync
   uv run playwright install chromium
   ```

2. **Configure `.env`** in the repository root:

   ```env
   SPOTIFY_CLIENT_ID=your_client_id
   SPOTIFY_CLIENT_SECRET=your_client_secret
   SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
   ```

3. **Export YouTube cookies to `cookies.json`**:

   - **Option A — Browser extension (recommended on WSL2 or separate OS):** Export Netscape `cookies.txt` while logged into `youtube.com` (e.g. with *Get cookies.txt LOCALLY*), then convert it:

     ```bash
     uv run python scripts/txt2json_cookies.py path/to/cookies.txt cookies.json
     ```

   - **Option B — Extract directly with `yt-dlp` (same OS as browser):** Replace `firefox` with `chrome`, `edge`, or `brave` as needed. Always include `--playlist-items 0` so `yt-dlp` does not paginate your YouTube Recommended feed:

     ```bash
     uv run yt-dlp --cookies-from-browser firefox --cookies cookies.txt --skip-download --playlist-items 0 "https://www.youtube.com"
     uv run python scripts/txt2json_cookies.py cookies.txt cookies.json
     ```

## Usage

### Extract only
```bash
uv run spm2ytm playlist "https://open.spotify.com/playlist/<playlist_id>"
```
Saves tracks to `data/playlists/<playlist_id>-<Playlist_Name>.txt`. On your first run, open the printed Spotify authorization URL in your browser and paste the full redirected callback URL back into the terminal (cached afterward in `~/.cache_spotify`).

### Extract and add to a YouTube playlist
```bash
uv run spm2ytm playlist "https://open.spotify.com/playlist/<playlist_id>" ytp "My YouTube Playlist"
```

### Add from an existing song file (skip Spotify extraction)
```bash
uv run spm2ytm ytp "My YouTube Playlist" --song-file "data/playlists/<playlist_file>.txt"
```

### Extract Liked Songs
```bash
uv run spm2ytm liked
```

### Useful Options
- `--headless` — run Chromium without a visible browser window
- `--workers N` — number of parallel `yt-dlp` search threads (default: `4`)
- `--cookies-path <path>` — custom path to `cookies.json` (default: `cookies.json`)
- `--output-path <dir>` — custom output directory for extracted `.txt` and `*-ID.txt` files

### Deduplicate a song file
```bash
uv run python scripts/cleanup_songsfile.py
```

## Testing

```bash
# Run offline unit tests
uv run pytest -m "not integration"

# Run live Spotify/YouTube/Playwright integration tests
uv run pytest -m integration
```

## Troubleshooting

- **First (or random) video added is from your Recommended sidebar instead of the song:** Fixed by scoping Playwright's `Save` / `More actions` locators to `ytd-watch-metadata #actions` so it waits for the main video's action bar to hydrate.
- **`403 Forbidden` when reading a Spotify playlist:** Under Spotify's February 2026 Dev Mode rules, copy/fork public playlists into your own Spotify account first, and ensure the app owner has Spotify Premium.
- **YouTube login failures or failed additions:** Refresh `cookies.json` and check debug screenshots saved under `data/logs/`.
