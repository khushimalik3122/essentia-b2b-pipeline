
# Essentia B2B Lead Pipeline

A zero-infrastructure MVP for discovering, scoring, drafting, and tracking high-intent B2B leads. The pipeline is designed to run with GitHub Actions and GitHub Pages.

## Architecture

- `src/scraper.py` discovers public company and hiring signals.
- `src/scorer.py` applies a transparent 0-100 rule-based score.
- `src/drafter.py` generates review-ready personalized outreach drafts.
- `src/app.ts` powers the TypeScript lead tracker.
- `data/leads.json` is the dashboard's static data store.

## Local setup

```bash
python -m pip install -r requirements.txt
python src/scraper.py --output data/leads.raw.json
python src/scorer.py --input data/leads.raw.json --output data/leads.json
python src/drafter.py --input data/leads.json --output data/leads.json
npx --yes typescript tsc -p tsconfig.json
python -m http.server 8080
```

Open `http://localhost:8080`. GitHub Pages deploys `index.html` and the compiled `app.js` automatically through `.github/workflows/deploy.yml`.
