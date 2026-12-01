import argparse
import json
from pathlib import Path


def cookies_txt_to_json(txt_path: str | Path, json_path: str | Path) -> list[dict]:
    """Convert a Netscape cookies.txt file into Playwright-compatible cookies.json.

    Preserves #HttpOnly_ cookies (commonly exported by browser extensions).
    """
    cookies = []
    with open(txt_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue

            http_only = False
            if line.startswith("#HttpOnly_"):
                http_only = True
                line = line[len("#HttpOnly_") :]
            elif line.startswith("#"):
                continue

            parts = line.split("\t")
            if len(parts) != 7:
                continue

            domain, _flag, path, secure, expiry, name, value = parts
            is_secure = secure.lower() == "true"

            cookie = {
                "domain": domain,
                "path": path,
                "secure": is_secure,
                "name": name,
                "value": value,
                "httpOnly": http_only,
                "sameSite": "Lax",
            }

            if expiry and expiry != "0":
                try:
                    cookie["expires"] = int(float(expiry))
                except ValueError:
                    pass

            cookies.append(cookie)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(cookies, f, indent=2)

    return cookies


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert Netscape cookies.txt to Playwright-compatible cookies.json."
    )
    parser.add_argument("txt_path", nargs="?", default="cookies.txt")
    parser.add_argument("json_path", nargs="?", default="cookies.json")
    args = parser.parse_args()

    cookies = cookies_txt_to_json(args.txt_path, args.json_path)
    print(f"Converted {len(cookies)} cookies to {args.json_path}")


if __name__ == "__main__":
    main()
