"""Score and enrich raw lead records with a transparent 0-100 rule engine."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

import pandas as pd


PRIMARY_TECH = {"python", "elixir", "phoenix", "aws", "machine learning", "ai", "data"}
SECONDARY_TECH = {"devops", "saas", "edtech"}


def score_lead(lead: dict) -> tuple[int, list[str], str]:
    tech = {str(item).lower() for item in lead.get("tech_signals", [])}
    hiring = [str(item) for item in lead.get("hiring_signals", [])]
    industry = str(lead.get("industry", "")).lower()

    score = 0
    reasons: list[str] = []

    matched_primary = sorted(PRIMARY_TECH.intersection(tech))
    score += min(30, len(matched_primary) * 8)
    if matched_primary:
        reasons.append(f"Primary stack match: {', '.join(matched_primary)}")

    matched_secondary = sorted(SECONDARY_TECH.intersection(tech))
    score += min(10, len(matched_secondary) * 5)

    if hiring:
        hiring_score = min(25, 10 + len(hiring) * 3)
        score += hiring_score
        reasons.append(f"{len(hiring)} relevant hiring signal(s)")

    if industry in {"edtech", "saas"}:
        score += 20
        reasons.append(f"Strategic {industry.upper()} fit")
    elif industry:
        score += 12
        reasons.append(f"Relevant {lead['industry']} fit")

    if {"python", "aws"} & tech:
        score += 10
        reasons.append("Cloud or Python delivery fit")
    if {"elixir", "phoenix"} & tech:
        score += 5
        reasons.append("Elixir/Phoenix delivery fit")

    score = max(0, min(100, score))
    service_fit = map_service_fit(tech, industry)
    return score, reasons, service_fit


def map_service_fit(tech: set[str], industry: str) -> str:
    if {"elixir", "phoenix"} & tech:
        return "Elixir + Backend Engineering"
    if {"machine learning", "ai", "data"} & tech:
        return "Data & AI Engineering"
    if "aws" in tech or "devops" in tech:
        return "DevOps & AWS"
    if "python" in tech:
        return "Python Development"
    if industry in {"edtech", "saas"}:
        return "Custom SaaS / EdTech Development"
    return "Technical Consulting"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score scraped B2B leads")
    parser.add_argument("--input", default="data/leads.raw.json")
    parser.add_argument("--output", default="data/leads.json")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    with input_path.open("r", encoding="utf-8") as handle:
        leads = json.load(handle)

    frame = pd.DataFrame(leads)
    for lead in leads:
        score, reasons, service_fit = score_lead(lead)
        lead["score"] = score
        lead["score_reasons"] = reasons
        lead["service_fit"] = service_fit

    leads.sort(key=lambda item: (-item["score"], item["company"].lower()))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(leads, handle, indent=2)
        handle.write("\n")
    print(f"Scored {len(leads)} leads")


if __name__ == "__main__":
    main()
