import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from playwright.sync_api import sync_playwright
from tqdm import tqdm

from spm2ytm.clients.yt_client import search_video_ytdlp

logger = logging.getLogger(__name__)

_PLAYWRIGHT_COOKIE_FIELDS = {
    "name",
    "value",
    "url",
    "domain",
    "path",
    "expires",
    "httpOnly",
    "secure",
    "sameSite",
}
_LOGS_DIR = Path("data") / "logs"


def _search_single_song(index: int, song: str) -> tuple[int, str]:
    """
    Worker function to search for a single song.

    Args:
        index: Original position of the song in the list
        song: Song name to search for

    Returns:
        Tuple of (index, video_id) - video_id is empty string if not found
    """
    try:
        video_id = search_video_ytdlp(song)
        if video_id:
            return (index, video_id)
        logger.warning(f"  ✗ No video found for: {song}")
        return (index, "")
    except Exception as e:
        logger.error(f"  ✗ Error searching for '{song}': {e}")
        return (index, "")


def generate_video_ids_file(song_file_path: str, max_workers: int = 4) -> str:
    """
    Reads a text file with song names (one per line),
    searches YouTube for each song using yt-dlp in parallel,
    and saves the video IDs to a new file with suffix '-ID.txt'.

    Args:
        song_file_path: Path to the text file containing song names
        max_workers: Number of parallel threads for yt-dlp searches (default: 4)

    Returns:
        Path to the generated video IDs file
    """
    logger.info(f"Reading songs from: {song_file_path}")

    song_path = Path(song_file_path)
    if not song_path.exists():
        raise FileNotFoundError(f"Song file not found: {song_file_path}")

    with open(song_path, "r", encoding="utf-8") as f:
        songs = [line.strip() for line in f if line.strip()]

    logger.info(f"Found {len(songs)} songs to process")
    logger.info(f"Using {max_workers} parallel workers for yt-dlp searches")

    output_path = song_path.parent / f"{song_path.stem}-ID.txt"
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_song = {
            executor.submit(_search_single_song, i, song): (i, song)
            for i, song in enumerate(songs)
        }

        with tqdm(total=len(songs), desc="Searching videos", unit="song") as pbar:
            for future in as_completed(future_to_song):
                index, song = future_to_song[future]
                try:
                    idx, video_id = future.result()
                    results[idx] = video_id
                    if video_id:
                        logger.debug(f"  ✓ [{idx + 1}/{len(songs)}] {song} → {video_id}")
                except Exception as e:
                    logger.error(f"  ✗ Unexpected error for '{song}': {e}")
                    results[index] = ""

                pbar.update(1)

    video_ids = [results.get(i, "") for i in range(len(songs))]

    found = sum(1 for vid in video_ids if vid)
    logger.info(f"Search complete: {found}/{len(songs)} videos found")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(video_ids))

    logger.info(f"Saved {len(video_ids)} video IDs to: {output_path}")

    return str(output_path)


def sanitize_cookies(raw_cookies: list[dict]) -> list[dict]:
    """Normalize and filter cookie dictionaries to Playwright's accepted schema."""
    fixed = []
    for raw_cookie in raw_cookies:
        c = dict(raw_cookie)

        if "expiry" in c and "expires" not in c:
            c["expires"] = c.pop("expiry")

        expires = c.get("expires")
        if expires is None or expires == 0:
            c.pop("expires", None)
        elif isinstance(expires, (int, float)):
            c["expires"] = int(expires)

        same_site = c.get("sameSite")
        if same_site not in ("Strict", "Lax", "None"):
            c["sameSite"] = "None" if c.get("secure") else "Lax"

        filtered = {k: v for k, v in c.items() if k in _PLAYWRIGHT_COOKIE_FIELDS}
        if "name" in filtered and "value" in filtered:
            fixed.append(filtered)

    return fixed


def load_cookies(context, cookies_path: Path) -> None:
    """
    Load and sanitize cookies for Playwright from a JSON file.

    Args:
        context: Playwright browser context
        cookies_path: Path to cookies.json file
    """
    if not cookies_path.exists():
        raise FileNotFoundError(f"Missing cookies.json at: {cookies_path}")

    raw = json.loads(cookies_path.read_text(encoding="utf-8"))
    fixed = sanitize_cookies(raw)
    context.add_cookies(fixed)
    logger.info(f"Loaded {len(fixed)} cookies successfully")


def _open_save_dialog(page) -> None:
    """Open the YouTube 'Save to playlist' dialog from the main video's action bar."""
    actions_bar = page.locator("ytd-watch-metadata #actions, #above-the-fold #actions").first
    actions_bar.wait_for(state="visible", timeout=15000)

    direct_save = actions_bar.locator("button[aria-label='Save to playlist']").first
    try:
        if direct_save.is_visible(timeout=2500):
            direct_save.click()
            logger.debug("  → Clicked direct Save button")
            return
    except Exception:
        pass

    three_dot_menu = actions_bar.locator(
        "button.yt-spec-button-shape-next[aria-label='More actions'], "
        "ytd-menu-renderer button[aria-label='More actions']"
    ).first
    three_dot_menu.wait_for(state="visible", timeout=10000)
    three_dot_menu.click()
    logger.debug("  → Clicked 3-dot menu")

    save_option = page.locator(
        "ytd-menu-service-item-renderer:has-text('Save'), "
        "yt-list-item-view-model:has-text('Save')"
    ).first
    save_option.wait_for(state="visible", timeout=5000)
    save_option.click()
    logger.debug("  → Clicked Save option")


def _select_playlist_in_dialog(page, playlist_name: str) -> bool:
    """Select the target playlist in YouTube's Save dialog.

    Returns True if added, False if the video was already in the playlist.
    """
    candidates = page.locator(
        "yt-list-item-view-model, ytd-playlist-add-to-option-renderer"
    ).filter(has_text=playlist_name)
    playlist_item = candidates.first
    playlist_item.wait_for(state="visible", timeout=7000)

    aria_label = playlist_item.get_attribute("aria-label") or ""
    if ", Selected" in aria_label or aria_label.endswith("Selected"):
        return False

    checkbox = playlist_item.locator("[aria-checked='true']")
    if checkbox.count() > 0:
        return False

    playlist_item.click()
    return True


def add_videos_to_playlist(
    video_ids_file: str,
    playlist_name: str,
    cookies_path: str = "cookies.json",
    headless: bool = False,
) -> None:
    """
    Uses Playwright to add videos to a YouTube playlist.

    Args:
        video_ids_file: Path to text file containing video IDs (one per line)
        playlist_name: Name of the pre-existing YouTube playlist
        cookies_path: Path to cookies.json file for authentication
        headless: Run Chromium in headless mode (default: False)
    """
    logger.info(f"Starting playlist creation for: {playlist_name}")

    video_ids_path = Path(video_ids_file)
    if not video_ids_path.exists():
        raise FileNotFoundError(f"Video IDs file not found: {video_ids_file}")

    with open(video_ids_path, "r", encoding="utf-8") as f:
        video_ids = [line.strip() for line in f if line.strip()]

    logger.info(f"Found {len(video_ids)} video IDs to add to playlist")

    cookies_file = Path(cookies_path)
    _LOGS_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()

        load_cookies(context, cookies_file)

        page = context.new_page()

        page.goto("https://www.youtube.com", wait_until="domcontentloaded")
        time.sleep(2)

        sign_in_btn = page.locator(
            "a[aria-label='Sign in'], button[aria-label='Sign in']"
        ).first
        if sign_in_btn.is_visible():
            logger.error("Not logged in! Cookies may be invalid.")
            page.screenshot(path=str(_LOGS_DIR / "debug_not_logged_in.png"))
            context.close()
            browser.close()
            raise RuntimeError("YouTube login failed. Please check cookies.json")

        logger.info("Successfully logged into YouTube")

        successful = 0
        skipped = 0
        failed = 0

        with tqdm(
            total=len(video_ids), desc="Adding to playlist", unit="video"
        ) as pbar:
            for i, video_id in enumerate(video_ids, 1):
                logger.info(f"[{i}/{len(video_ids)}] Processing video ID: {video_id}")

                try:
                    page.goto(
                        f"https://www.youtube.com/watch?v={video_id}",
                        wait_until="domcontentloaded",
                    )
                    time.sleep(2)

                    _open_save_dialog(page)
                    time.sleep(1)

                    added = _select_playlist_in_dialog(page, playlist_name)
                    if added:
                        logger.info(f"  ✓ Added to playlist: {playlist_name}")
                        successful += 1
                    else:
                        logger.info(f"  • Already in playlist: {playlist_name}")
                        skipped += 1

                    time.sleep(1)
                    # YouTube's 2026 UI may auto-close the dialog after selection;
                    # Escape safely closes it if still open.
                    page.keyboard.press("Escape")
                    time.sleep(0.5)

                except Exception as e:
                    logger.error(f"  ✗ Failed to add video {video_id}: {e}")
                    page.screenshot(
                        path=str(_LOGS_DIR / f"debug_error_{video_id}.png")
                    )
                    failed += 1

                pbar.update(1)

        logger.info(
            f"Finished! Added: {successful}, Already present: {skipped}, Failed: {failed}"
        )

        time.sleep(1)
        context.close()
        browser.close()


def create_youtube_playlist_from_spotify(
    song_file_path: str,
    playlist_name: str,
    cookies_path: str = "cookies.json",
    headless: bool = False,
    max_workers: int = 4,
) -> None:
    """
    Complete workflow: Convert Spotify playlist text file to YouTube playlist.

    Args:
        song_file_path: Path to text file with song names (from Spotify)
        playlist_name: Name of pre-existing YouTube playlist
        cookies_path: Path to cookies.json for YouTube authentication
        headless: Run Chromium in headless mode (default: False)
        max_workers: Number of parallel workers for yt-dlp searches (default: 4)
    """
    logger.info("=" * 60)
    logger.info("Starting Spotify → YouTube playlist conversion")
    logger.info("=" * 60)

    logger.info("STEP 1: Generating video IDs from song names...")
    video_ids_file = generate_video_ids_file(song_file_path, max_workers=max_workers)

    logger.info("STEP 2: Adding videos to YouTube playlist...")
    add_videos_to_playlist(
        video_ids_file,
        playlist_name,
        cookies_path=cookies_path,
        headless=headless,
    )

    logger.info("=" * 60)
    logger.info("Playlist conversion complete!")
    logger.info("=" * 60)
