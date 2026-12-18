# Web Scraper for Quotes

A polite Python web scraper that collects quotes from [quotes.toscrape.com](https://quotes.toscrape.com), follows the "Next" link through every page, and saves the results as clean JSON and readable text.

Built for InternCircle Python Programming, Project 04.

## Source and why it is allowed

**Source:** https://quotes.toscrape.com

This website is built for practising web scraping, so it is safe and allowed to scrape. It has no login, and it contains no personal data (only public quotes, authors and tags).

## Scraping rules I follow

- Only the practice site above is scraped
- Reads `/robots.txt` first and only fetches URLs it allows
- Sends a descriptive `User-Agent` header
- Uses a 10-second timeout on every request
- Waits at least 1 second between requests (`time.sleep`)
- Handles failed requests: the error is printed and the quotes collected so far are still saved
- Never touches pages behind a login and never collects personal data

## Requirements

- Python 3.10 or newer
- `requests` and `beautifulsoup4`

```bash
pip install -r requirements.txt
```

## How to run

```bash
python scraper.py
```

Useful options:

```bash
python scraper.py --max-pages 3        # only scrape the first 3 pages
python scraper.py --delay 2            # wait 2 seconds between requests
python scraper.py --output-dir output  # save files into a folder
```

## Output

| File | Contents |
|---|---|
| `quotes.json` | All quotes as a JSON list (text, author, tags) |
| `quotes.txt` | The same quotes in a readable numbered list |

Example JSON record:

```json
{
  "text": "The quote text appears here.",
  "author": "Author Name",
  "tags": ["tag-one", "tag-two"]
}
```

At the end the program prints a summary: the number of quotes, the most quoted author and the most common tag.

## How it works

1. `scrape()` fetches a page with `requests` and calls `raise_for_status()`.
2. `parse_quotes()` uses BeautifulSoup CSS selectors (`div.quote`, `span.text`, `small.author`, `a.tag`) to read each quote into a dictionary.
3. `safe_text()` checks for `None` before calling `get_text`, so a missing tag never crashes the scraper.
4. The `li.next a` link is followed until it disappears.
5. Results are saved with `json.dump(indent=2, ensure_ascii=False)` and written to a text file.

All selectors live in the `SELECTORS` dictionary at the top of `scraper.py`. If the website changes, that is the only place to update.

## Project files

- `scraper.py` - the scraper
- `requirements.txt` - dependencies
- `quotes.json` - scraped data
- `quotes.txt` - readable version of the data
- `README.md` - this file
