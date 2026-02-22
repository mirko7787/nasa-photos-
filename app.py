"""
Simple Flask app that shows a random NASA APOD image.

How it works:
1) Reads NASA_API_KEY from .env
2) Calls NASA APOD API for a random item
3) Retries if NASA returns a video
4) Renders the image and details in a web page
"""

from __future__ import annotations

import os

import requests
from dotenv import load_dotenv
from flask import Flask, render_template

APOD_URL = "https://api.nasa.gov/planetary/apod"
MAX_IMAGE_RETRIES = 10

app = Flask(__name__)


def get_api_key() -> str:
    """Load API key from .env."""
    load_dotenv()
    api_key = os.getenv("NASA_API_KEY")
    if not api_key:
        raise ValueError("NASA_API_KEY is missing in .env")
    return api_key


def get_random_apod_image(api_key: str) -> dict:
    """Return metadata for a random APOD image entry."""
    params = {"api_key": api_key, "count": 1}

    for _ in range(MAX_IMAGE_RETRIES):
        response = requests.get(APOD_URL, params=params, timeout=30)
        response.raise_for_status()
        item = response.json()[0]

        if item.get("media_type") == "image":
            return item

    raise RuntimeError("Could not fetch an APOD image after several tries.")


@app.route("/")
def home():
    """Render one random image each page load."""
    api_key = get_api_key()
    item = get_random_apod_image(api_key)

    # Prefer HD link if available.
    image_url = item.get("hdurl") or item.get("url")
    if not image_url:
        raise RuntimeError("No image URL found in NASA response.")

    return render_template(
        "index.html",
        title=item.get("title", "NASA APOD"),
        date=item.get("date", "Unknown date"),
        explanation=item.get("explanation", "No description available."),
        image_url=image_url,
        copyright_name=item.get("copyright"),
    )


if __name__ == "__main__":
    # debug=True is helpful while learning; turn it off for production.
    app.run(debug=True)
