import time
from typing import Optional
from urllib.parse import urlencode

import pandas as pd
import requests
from bs4 import BeautifulSoup
from bs4.element import Tag
from requests import Response
from requests.exceptions import RequestException

# Easy-to-change base URL. Replace this with your target job board domain.
BASE_URL = "https://realpython.github.io/fake-jobs/"
OUTPUT_FILE = "jobs.csv"
MAX_PAGES = 5
REQUEST_TIMEOUT = 15
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2
REQUEST_DELAY_SECONDS = 1

# CSS selectors can be adjusted per target site.
JOB_CARD_SELECTORS = ["div.card-content", "article.job-card", "div.job-card"]
TITLE_SELECTORS = ["h2.title", "h2.job-title"]
COMPANY_SELECTORS = [
    "h3.subtitle.is-6.company",
    "h3.company",
    ".company",
    "[data-testid='company']",
]
LOCATION_SELECTORS = ["p.location", "span.location", "div.location"]

# Browser-like headers to reduce the chance of blocked requests.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}


def clean_text(value: Optional[str]) -> str:
    """Normalize whitespace and remove extra spaces/newlines."""
    if not value:
        return ""
    return " ".join(value.split())


def select_first(card: Tag, selectors: list[str]):
    """Return the first matching element for any selector in order."""
    for selector in selectors:
        found = card.select_one(selector)
        if found:
            return found
    return None


def extract_company(card: Tag, location_text: str) -> str:
    """Extract company name using selectors with a text-order fallback."""
    company_el = select_first(card, COMPANY_SELECTORS)
    if company_el:
        return clean_text(company_el.get_text())

    # Fallback: in many job cards, company appears immediately before location.
    candidate_lines = [
        clean_text(line)
        for line in card.get_text("\n", strip=True).splitlines()
        if clean_text(line)
    ]

    if location_text and location_text in candidate_lines:
        location_idx = candidate_lines.index(location_text)
        if location_idx > 0:
            return candidate_lines[location_idx - 1]

    return ""


def build_page_url(base_url: str, page_number: int) -> str:
    """Build a paginated URL using a query parameter named 'page'."""
    query = urlencode({"page": page_number})
    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}{query}"


def fetch_page(url: str, retries: int = MAX_RETRIES) -> Optional[str]:
    """Fetch one page with retry handling for transient errors."""
    for attempt in range(1, retries + 1):
        try:
            response: Response = requests.get(
                url,
                headers=HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return response.text
        except RequestException as error:
            print(f"Request failed (attempt {attempt}/{retries}) for {url}: {error}")
            if attempt < retries:
                time.sleep(RETRY_DELAY_SECONDS)
            else:
                print(f"Skipping URL after {retries} failed attempts: {url}")
    return None


def parse_jobs(html: str) -> list[dict[str, str]]:
    """Extract job_title, company, and location from a page."""
    soup = BeautifulSoup(html, "html.parser")
    cards: list = []
    for selector in JOB_CARD_SELECTORS:
        cards = soup.select(selector)
        if cards:
            break

    jobs: list[dict[str, str]] = []

    for card in cards:
        title_el = select_first(card, TITLE_SELECTORS)
        location_el = select_first(card, LOCATION_SELECTORS)

        location_text = clean_text(location_el.get_text() if location_el else "")
        company_text = extract_company(card, location_text)

        jobs.append(
            {
                "job_title": clean_text(title_el.get_text() if title_el else ""),
                "company": company_text,
                "location": location_text,
            }
        )

    return jobs


def scrape_jobs(base_url: str, max_pages: int = MAX_PAGES) -> list[dict[str, str]]:
    """Loop through paginated pages and collect job rows."""
    all_jobs: list[dict[str, str]] = []
    seen_signatures: set[tuple[str, str, str]] = set()

    for page_number in range(1, max_pages + 1):
        page_url = build_page_url(base_url, page_number)
        print(f"Scraping page {page_number}/{max_pages}: {page_url}")

        html = fetch_page(page_url)
        if html is None:
            continue

        page_jobs = parse_jobs(html)

        unique_page_jobs: list[dict[str, str]] = []
        for job in page_jobs:
            signature = (job["job_title"], job["company"], job["location"])
            if signature not in seen_signatures:
                seen_signatures.add(signature)
                unique_page_jobs.append(job)

        print(
            f"Found {len(page_jobs)} jobs on page {page_number} "
            f"({len(unique_page_jobs)} new)"
        )

        if not unique_page_jobs:
            # Stop early once no new jobs are found.
            break

        all_jobs.extend(unique_page_jobs)
        time.sleep(REQUEST_DELAY_SECONDS)

    return all_jobs


def save_to_csv(rows: list[dict[str, str]], path: str) -> None:
    """Save results to CSV with required column headers."""
    if not rows:
        print("No jobs found. CSV not written.")
        return

    dataframe = pd.DataFrame(rows, columns=["job_title", "company", "location"])
    dataframe.to_csv(path, index=False, encoding="utf-8")
    print(f"Saved {len(dataframe)} rows to {path}")


def main() -> None:
    """Run the scraper end-to-end."""
    print("Starting Job Scraper...")
    jobs = scrape_jobs(BASE_URL, MAX_PAGES)
    save_to_csv(jobs, OUTPUT_FILE)
    print("Scraping complete.")


if __name__ == "__main__":
    main()
