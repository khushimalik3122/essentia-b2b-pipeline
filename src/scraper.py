"""Collect public, low-volume startup signals for the Essentia lead pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


SEED_COMPANIES = [
    {"name": "Analytics Vidhya", "domain": "analyticsvidhya.com", "industry": "EdTech"},
    {"name": "Careers360", "domain": "careers360.com", "industry": "EdTech"},
    {"name": "CodeSee", "domain": "codesee.io", "industry": "SaaS"},
    {"name": "Dub", "domain": "dub.co", "industry": "SaaS"},
    {"name": "Wasp", "domain": "wasp-lang.dev", "industry": "Developer Tools"},
]

SIGNAL_TERMS = (
    "python",
    "elixir",
    "phoenix",
    "aws",
    "ai",
    "machine learning",
    "data",
    "devops",
    "hiring",
)
SIGNAL_PATTERNS = {
    term: re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
    for term in SIGNAL_TERMS
}
CAREER_LABEL_PATTERN = re.compile(
    r"\b(?:careers?|open positions|view (?:all )?(?:open )?(?:roles|positions)|"
    r"join (?:our )?team)\b",
    re.IGNORECASE,
)
CAREER_PATH_PATTERN = re.compile(
    r"/(?:careers?|jobs?|open[- ]positions|job[- ]openings)(?:/|$)",
    re.IGNORECASE,
)
ROLE_TITLE_PATTERN = re.compile(
    r"\b(?:(?:senior|staff|lead|principal|junior|associate)\s+)?"
    r"(?:software|frontend|front-end|backend|back-end|full[- ]stack|data|"
    r"machine learning|ml|devops|cloud|platform|site reliability|security|qa|"
    r"test)\s+(?:engineer|developer|scientist|analyst|architect|administrator|"
    r"specialist)\b|\bproduct manager\b",
    re.IGNORECASE,
)
ATS_HOST_PATTERN = re.compile(
    r"(?:greenhouse\.io|lever\.co|ashbyhq\.com|workable\.com|workdayjobs\.com)$",
    re.IGNORECASE,
)
LOGGER = logging.getLogger("lead_scraper")


def fetch_text(session: requests.Session, url: str, timeout: int) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def extract_signals(html: str, include_jobs: bool = False) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    normalized = re.sub(r"\s+", " ", text).lower()
    found_signals = sorted(
        term for term, pattern in SIGNAL_PATTERNS.items() if pattern.search(normalized)
    )

    jobs: list[str] = []
    if include_jobs:
        for link in soup.select("a[href]"):
            label = " ".join(link.stripped_strings)
            if label and ROLE_TITLE_PATTERN.search(label):
                jobs.append(label.strip())
    return found_signals, list(dict.fromkeys(jobs))[:20]


def find_career_links(html: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: list[str] = []
    for link in soup.select("a[href]"):
        href = link["href"].strip()
        label = " ".join(link.stripped_strings)
        url = urljoin(page_url, href)
        parsed = urlparse(url)
        is_career_link = (
            CAREER_PATH_PATTERN.search(parsed.path) is not None
            or ATS_HOST_PATTERN.search(parsed.hostname or "") is not None
            or CAREER_LABEL_PATTERN.search(label) is not None
        )
        if (
            is_career_link
            and parsed.scheme in {"http", "https"}
            and url not in links
        ):
            links.append(url)
    return links[:5]


def discover_company(session: requests.Session, company: dict[str, str], timeout: int) -> dict:
    domain = company["domain"].strip()
    queue = [
        (f"https://{domain}", False),
        (f"https://{domain}/careers", True),
        (f"https://{domain}/jobs", True),
    ]
    signal_set: set[str] = set()
    job_titles: list[str] = []
    visited: set[str] = set()
    pages_fetched = 0

    while queue and len(visited) < 8:
        url, is_career_page = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)
        try:
            html = fetch_text(session, url, timeout)
            pages_fetched += 1
            signals, jobs = extract_signals(html, include_jobs=is_career_page)
            signal_set.update(signals)
            job_titles.extend(jobs)
            if not is_career_page:
                queue.extend(
                    (career_url, True)
                    for career_url in find_career_links(html, url)
                    if career_url not in visited
                )
            time.sleep(0.35)
        except requests.RequestException as error:
            LOGGER.warning("%s: could not fetch %s: %s", company["name"], url, error)
            continue

    signals = sorted(signal_set)
    unique_jobs = list(dict.fromkeys(job_titles))[:20]
    LOGGER.info(
        "%s: fetched %d page(s), found %d tech signal(s) and %d role(s)",
        company["name"],
        pages_fetched,
        len(signals),
        len(unique_jobs),
    )
    return {
        "company": company["name"],
        "domain": domain,
        "industry": company["industry"],
        "website": f"https://{domain}",
        "tech_signals": signals,
        "hiring_signals": unique_jobs,
        "decision_makers": [],
        "contact_email": "",
        "status": "new",
        "outreach": {"sent": 0, "reply": 0, "meeting": 0},
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "source": "public_company_pages",
    }


def load_seed_companies() -> list[dict[str, str]]:
    seed_path = os.getenv("SEED_COMPANIES_PATH")
    if not seed_path:
        return SEED_COMPANIES
    path = Path(seed_path)
    if not path.exists():
        raise FileNotFoundError(f"SEED_COMPANIES_PATH not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Seed company file must contain a JSON array")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover public B2B lead signals")
    parser.add_argument("--output", default="data/leads.raw.json")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    timeout = int(os.getenv("SCRAPER_TIMEOUT", "12"))
    session = requests.Session()
    session.headers.update(
        {"User-Agent": "Essentia-B2B-Pipeline/1.0 (public signal collection)"}
    )

    leads = [
        discover_company(session, company, timeout)
        for company in load_seed_companies()
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(leads, handle, indent=2)
        handle.write("\n")
    print(f"Wrote {len(leads)} leads to {output}")


if __name__ == "__main__":
    main()
