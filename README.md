# Semiconductor Supply Chain Tracker

A Streamlit dashboard that models the AI chip supply chain as a network (46 companies, 227 sourced
dependency arrows). Knock out any company, country or made-up disaster and watch the damage flow
downstream to AI chips, data centers and everyday products. Free to run: no paid APIs.

> Simplified model built from public data. Results show what the data implies, not predictions.

## What it does
- **Network shock map**: pick a company and a severity (0-100%); damage flows supplier → customer
  in supply order (topological sort). Each hit = supplier damage × dependency weight; the worst hit is kept.
- **Presets**: Taiwan blockade, Taiwan earthquake (2024-style), US export ban on China, Japan earthquake,
  Korea memory disruption, ASML halt.
- **Story mode**: type a silly disaster ("A giant monster lands in Japan and heads for TSMC") and keyword
  matching turns it into knockouts. Only places and severity matter.
- **Backups, timeline and recovery**: alternatives absorb part of the loss; inventory cushions the first
  weeks; companies recover over months.
- **Real-world impact, stock moves, recommendations, sensitivity check, country view, HHI concentration**.
- **Methodology page** explaining every number, generated from the data files.

## Run it on a Mac
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Data
All numbers live in `data/` (CSV/JSON) with a source, date and status (reported, share-based or estimate):
`companies.csv`, `edges.csv` (dependency weights), `market_share.csv`, `backups.csv`, `assumptions.json`,
`scenarios.json`, `keywords.json`, `recommendations.json`, `products.json`, `historical_events.csv`.
Main sources: TrendForce, Gartner, Futurum Group, IDC, Synergy Research, Mercury Research, SIA/BCG,
US Commerce Department, BLS, company filings. Most dependency weights are estimates and are labeled as such.

## Code
- `app.py`: Streamlit pages and layout
- `src/model.py`: graph, shock math, backups, timeline, country view, fixes, sensitivity
- `src/story.py`: story-mode keyword parser and headlines
- `src/hhi.py`: market concentration
- `src/network_view.py`: interactive network (pyvis)
- `src/charts.py`, `src/impact.py`, `src/market.py`, `src/methodology.py`, `src/data.py`

## Docs
- [FINDINGS.md](FINDINGS.md): one-page memo on what the data shows, with recommendations
- [WALKTHROUGH.md](WALKTHROUGH.md): how data flows from the files to the dashboard, one full worked example, and quiz questions
- [INTERVIEW_PREP.md](INTERVIEW_PREP.md): 15 likely interview questions with short answers
