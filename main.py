"""
Download a random NASA Astronomy Picture of the Day (APOD) image.

How it works:
1) Load your NASA API key from .env
2) Request a random APOD entry
3) Retry if NASA returns a video instead of an image
4) Download the image into the images/ folder
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

APOD_URL = "https://api.nasa.gov/planetary/apod"
IMAGES_DIR = Path("images")
MAX_IMAGE_RETRIES = 10


def get_api_key() -> str:
    """Read API key from .env and return it."""
    load_dotenv()
    api_key = os.getenv("NASA_API_KEY")

    if not api_key:
        raise ValueError(
            "NASA_API_KEY was not found. Add it to your .env file first."
        )

    return api_key


def get_random_apod_image_metadata(api_key: str) -> dict:
    """Fetch random APOD data and return the first image item found."""
    params = {"api_key": api_key, "count": 1}

    for _ in range(MAX_IMAGE_RETRIES):
        response = requests.get(APOD_URL, params=params, timeout=30)
        response.raise_for_status()

        # With count=1, NASA returns a list with one entry.
        item = response.json()[0]

        if item.get("media_type") == "image":
            return item

    raise RuntimeError("Could not find an image after several tries. Try again.")


def build_filename(item: dict, image_url: str) -> str:
    """Build a clean filename using APOD date and title."""
    date_part = item.get("date", datetime.now().strftime("%Y-%m-%d"))
    title_part = item.get("title", "nasa_apod")

    # Keep letters, numbers, spaces, and simple separators.
    safe_title = "".join(
        ch for ch in title_part if ch.isalnum() or ch in (" ", "-", "_")
    ).strip()
    safe_title = safe_title.replace(" ", "_")[:80] or "nasa_apod"

    # Try to keep original extension. Fallback to .jpg.
    extension = Path(image_url).suffix or ".jpg"
    return f"{date_part}_{safe_title}{extension}"


def download_image(image_url: str, output_path: Path) -> None:
    """Download image bytes and save them to disk."""
    response = requests.get(image_url, timeout=60)
    response.raise_for_status()
    output_path.write_bytes(response.content)


def main() -> None:
    """Run the download flow."""
    api_key = get_api_key()
    IMAGES_DIR.mkdir(exist_ok=True)

    item = get_random_apod_image_metadata(api_key)

    # Prefer the high-resolution image when available.
    image_url = item.get("hdurl") or item.get("url")
    if not image_url:
        raise RuntimeError("NASA response did not include an image URL.")

    filename = build_filename(item, image_url)
    output_path = IMAGES_DIR / filename

    download_image(image_url, output_path)

    print(f"Downloaded: {output_path}")
    print(f"Title: {item.get('title', 'Unknown')}")
    print(f"Date: {item.get('date', 'Unknown')}")


if __name__ == "__main__":
    main()
