"""Generate personalized, review-ready cold-email drafts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def generate_draft(lead: dict) -> dict:
    company = lead["company"]
    role = lead.get("service_fit", "Technical Consulting")
    hiring_signals = lead.get("hiring_signals", [])

    if hiring_signals:
        signal_text = f"I noticed public hiring signals around {hiring_signals[0].strip().lower()},"
    elif lead.get("tech_signals"):
        signal_text = f"I noticed {company}'s public tech footprint around {', '.join(lead['tech_signals'][:3])},"
    else:
        signal_text = f"I've been following {company}'s growth,"

    subject = f"Helping {company} scale with {role}"
    body = (
        f"Hi {{first_name}},\n\n"
        f"{signal_text} and it looks like {role.lower()} may be a timely priority.\n\n"
        "At Essentia.dev, we help early-growth teams ship reliable software and "
        "avoid costly technical debt across Python, Elixir, AWS, and data/AI programs.\n\n"
        "Would you be open to a free 40-minute technical consultation to compare priorities "
        "and identify a practical next step?\n\n"
        "Best,\nKhushi Malik\nEssentia.dev"
    )
    return {"subject": subject, "body": body, "status": "draft_ready"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Draft personalized outreach")
    parser.add_argument("--input", default="data/leads.json")
    parser.add_argument("--output", default="data/leads.json")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    with input_path.open("r", encoding="utf-8") as handle:
        leads = json.load(handle)

    for lead in leads:
        lead["draft"] = generate_draft(lead)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(leads, handle, indent=2)
        handle.write("\n")
    print(f"Drafted outreach for {len(leads)} leads")


if __name__ == "__main__":
    main()
