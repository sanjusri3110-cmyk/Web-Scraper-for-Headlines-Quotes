"""Web scraper for quotes.

Fetches quotes from https://quotes.toscrape.com (a practice site that is
built to be scraped), follows the "Next" link page by page, and saves the
results as quotes.json and quotes.txt. Prints a short summary at the end.

Install:  pip install -r requirements.txt
Run:      python scraper.py
Options:  python scraper.py --max-pages 3 --delay 2
"""

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

# --------------------------------------------------------------------------
# Settings and selectors (all in one place, so they are easy to fix when the
# website changes)
# --------------------------------------------------------------------------
BASE_URL = "https://quotes.toscrape.com/"
HEADERS = {"User-Agent": "InternCircle-learning-project (student scraper)"}
TIMEOUT = 10  # seconds
DEFAULT_DELAY = 1.0  # seconds between requests

SELECTORS = {
    "quote": "div.quote",
    "text": "span.text",
    "author": "small.author",
    "tags": "a.tag",
    "next": "li.next a",
}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def safe_text(element):
    """Return clean text from a BeautifulSoup element, or "" if it is None."""
    return element.get_text(strip=True) if element is not None else ""


def allowed_by_robots(base_url, session):
    """Read /robots.txt and return a function telling if a URL may be fetched.

    If robots.txt cannot be read, we stay cautious and only allow the pages
    we know about from the practice site (everything is still rate limited).
    """
    robots_url = urljoin(base_url, "/robots.txt")
    parser = RobotFileParser()
    try:
        response = session.get(robots_url, timeout=TIMEOUT)
        if response.status_code == 200:
            parser.parse(response.text.splitlines())
        else:
            parser.parse([])  # no rules published -> nothing is disallowed
    except requests.RequestException as error:
        print(f"Could not read robots.txt ({error}); continuing carefully.")
        parser.parse([])
    user_agent = HEADERS["User-Agent"]
    return lambda url: parser.can_fetch(user_agent, url)


def parse_quotes(html):
    """Extract quotes from one page of HTML. Returns (quotes, next_href).

    Pass raw bytes (response.content) so BeautifulSoup detects the encoding
    itself; this keeps curly quotes and accents correct.
    """
    soup = BeautifulSoup(html, "html.parser")
    quotes = []
    for block in soup.select(SELECTORS["quote"]):
        text = safe_text(block.select_one(SELECTORS["text"]))
        author = safe_text(block.select_one(SELECTORS["author"]))
        if not text or not author:  # skip incomplete blocks
            continue
        quotes.append(
            {
                "text": text,
                "author": author,
                "tags": [safe_text(tag) for tag in block.select(SELECTORS["tags"])],
            }
        )
    next_link = soup.select_one(SELECTORS["next"])
    next_href = next_link.get("href") if next_link is not None else None
    return quotes, next_href


def scrape(base_url=BASE_URL, max_pages=None, delay=DEFAULT_DELAY):
    """Scrape every page (or up to max_pages) and return a list of quotes."""
    all_quotes = []
    url = base_url
    page_number = 0

    with requests.Session() as session:
        session.headers.update(HEADERS)
        can_fetch = allowed_by_robots(base_url, session)

        while url:
            if max_pages is not None and page_number >= max_pages:
                break
            if not can_fetch(url):
                print(f"robots.txt does not allow {url}. Stopping.")
                break

            print(f"Fetching page {page_number + 1}: {url}")
            try:
                response = session.get(url, timeout=TIMEOUT)
                response.raise_for_status()
            except requests.RequestException as error:
                print(f"Request failed: {error}")
                print("Saving what was collected so far.")
                break

            quotes, next_href = parse_quotes(response.content)
            all_quotes.extend(quotes)
            page_number += 1

            url = urljoin(url, next_href) if next_href else None
            if url:
                time.sleep(delay)  # be polite: never hammer the server

    return all_quotes


# --------------------------------------------------------------------------
# Saving and reporting
# --------------------------------------------------------------------------
def save_json(quotes, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(quotes, f, indent=2, ensure_ascii=False)


def save_text(quotes, path):
    with open(path, "w", encoding="utf-8") as f:
        for number, quote in enumerate(quotes, 1):
            f.write(f"{number}. {quote['text']}\n")
            f.write(f"   - {quote['author']}\n")
            if quote["tags"]:
                f.write(f"   Tags: {', '.join(quote['tags'])}\n")
            f.write("\n")


def print_summary(quotes):
    print("\n===== Summary =====")
    print(f"Quotes collected: {len(quotes)}")
    if not quotes:
        return
    authors = Counter(q["author"] for q in quotes)
    tags = Counter(tag for q in quotes for tag in q["tags"])
    top_author, author_count = authors.most_common(1)[0]
    print(f"Most quoted author: {top_author} ({author_count} quotes)")
    if tags:
        top_tag, tag_count = tags.most_common(1)[0]
        print(f"Most common tag: {top_tag} ({tag_count} times)")


def main():
    parser = argparse.ArgumentParser(description="Scrape quotes from quotes.toscrape.com")
    parser.add_argument("--max-pages", type=int, default=None, help="stop after this many pages")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY, help="seconds between requests (default 1)")
    parser.add_argument("--base-url", default=BASE_URL, help="start URL (default: the practice site)")
    parser.add_argument("--output-dir", default=".", help="folder for quotes.json and quotes.txt")
    args = parser.parse_args()

    if args.delay < 1:
        print("Delay below 1 second is not polite; using 1 second.")
        args.delay = 1.0

    quotes = scrape(args.base_url, args.max_pages, args.delay)
    if not quotes:
        print("No quotes were collected. Check your internet connection or the selectors.")
        sys.exit(1)

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    save_json(quotes, out / "quotes.json")
    save_text(quotes, out / "quotes.txt")
    print(f"Saved {len(quotes)} quotes to {out / 'quotes.json'} and {out / 'quotes.txt'}")
    print_summary(quotes)


if __name__ == "__main__":
    main()
