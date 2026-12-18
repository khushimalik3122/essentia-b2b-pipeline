"""Collect public, low-volume startup signals for the Essentia lead pipeline."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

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


def fetch_text(session: requests.Session, url: str, timeout: int) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def extract_signals(html: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    normalized = re.sub(r"\s+", " ", text).lower()
    found_signals = sorted({term for term in SIGNAL_TERMS if term in normalized})

    jobs: list[str] = []
    for link in soup.select("a[href]"):
        label = " ".join(link.stripped_strings)
        href = link["href"]
        if re.search(r"engineer|developer|data|machine learning|ai\b", f"{label} {href}", re.I):
            jobs.append(label.strip() or href)
    return found_signals, list(dict.fromkeys(jobs))[:20]


def discover_company(session: requests.Session, company: dict[str, str], timeout: int) -> dict:
    domain = company["domain"].strip()
    candidates = [
        f"https://{domain}",
        f"https://{domain}/careers",
        f"https://{domain}/jobs",
    ]
    signal_set: set[str] = set()
    job_titles: list[str] = []

    for url in candidates:
        try:
            html = fetch_text(session, url, timeout)
            signals, jobs = extract_signals(html)
            signal_set.update(signals)
            job_titles.extend(jobs)
            time.sleep(0.35)
        except (requests.RequestException, TimeoutError):
            continue

    signals = sorted(signal_set)
    return {
        "company": company["name"],
        "domain": domain,
        "industry": company["industry"],
        "website": f"https://{domain}",
        "tech_signals": signals,
        "hiring_signals": list(dict.fromkeys(job_titles)),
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
