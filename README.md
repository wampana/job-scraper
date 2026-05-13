# JobPulse Scraper

A Python-based web scraping tool that extracts job listings from job boards and exports structured data into CSV format.

## Features

- Scrapes job title, company, and location
- Handles pagination automatically
- Clean and structured data output
- CSV export using Pandas
- Built with Requests + BeautifulSoup

## Tech Stack

- Python
- Requests
- BeautifulSoup
- Pandas

## Installation

```bash
git clone https://github.com/yourusername/jobpulse-scraper.git
cd jobpulse-scraper
pip install -r requirements.txt
```

## Run

```bash
python scraper.py
```

## Output

Running the scraper generates a jobs.csv file with these columns:

- job_title
- company
- location
