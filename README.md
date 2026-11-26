# Hawky Intelligence — Breltz Returns & Profitability

A local Streamlit control centre built around reproducible synthetic Breltz Bags data. It separates customer initiated returns, RTO, exchange, cancellation and tracks return adjusted campaign revenue. All business records and financial figures are synthetic.

## Features

- Executive overview with filters, sales trend and return cost.
- Return intelligence with separate customer return and RTO rates.
- Campaign profitability using order `campaign_id` attribution and retained revenue.
- Product and creative claim mismatch review.
- SQLite backed return prevention action cases.
- Order 360 search across orders, support and return records.
- Aggregated context AI analyst and on demand Gemini verdict with deterministic local fallback.
- Data explorer with search and filtered CSV export.

## Architecture

`app.py` contains the Streamlit views; `services/analytics_engine.py` defines reusable order level metrics; `services/data_loader.py` loads source CSVs; `services/database_service.py` persists prevention cases; and `services/gemini_service.py` uses Google's current Interactions API with structured pattern briefs, diagnostic errors and a safe local fallback. Synthetic source CSVs are under `data/raw/`.

## Local setup

```powershell
cd hawky_breltz
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m data_generation.generate_all
streamlit run app.py
```

The app works without Gemini credentials. To enable Gemini, copy `.env.example` to `.env` and set `GEMINI_API_KEY` (or `GOOGLE_API_KEY`; when both exist, `GOOGLE_API_KEY` takes precedence); optionally set `GEMINI_MODEL` (default `gemini-3.5-flash-lite`). Keep `.env` private. Gemini is called only when a user clicks Generate AI Verdict, writes a pattern brief, or submits a chatbot question. Only aggregated metrics are sent.

## Metrics

- Customer return rate = unique customer return or exchange orders among delivered orders / unique delivered orders.
- RTO rate = unique RTO orders / unique shipped orders (delivered, in transit or failed).
- Overall outcome rate = unique orders linked to any return record / filtered unique orders.
- Return cost = sum of reverse pickup, QC, repacking and recorded inventory loss.
- Retained ROAS = campaign linked retained order revenue / campaign spend. Customer returns and RTO are excluded; exchanges are retained pending a refund/revenue adjustment limitation.

Denominators are order level. Pending outcomes are included if recorded; recent cohorts may be incomplete. Campaign linkage is synthetic last touch and does not establish causal ad lift.

## Regenerate data and tests

```powershell
python -m data_generation.generate_all
python -m pytest
```

Generation uses a fixed seed (`DATA_RANDOM_SEED`, default 42) and writes source CSVs under `data/raw/`. The SQLite demo action database is initialized automatically at `data/database/hawky.sqlite3`.

## GitHub and Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub. Authorize Streamlit to access `PRAN5HU/HAWKY`.
2. Select **Create app** and choose the existing app/repository flow.
3. Set **Repository** to `PRAN5HU/HAWKY`, **Branch** to `main`, and **Main file path** to `app.py` (the project root in this repository).
4. Open **Advanced settings**. Python 3.12 is a suitable choice; dependencies install from the root `requirements.txt`.
5. Paste the following TOML into **Secrets**:

```toml
GEMINI_API_KEY = "your-key"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

6. Save and deploy. Check the deployment logs if the build fails. The app reads `GEMINI_API_KEY` or `GOOGLE_API_KEY` from Streamlit Secrets; a missing or invalid key leaves the local fallback available. The real `.env` is excluded from Git; never paste its contents into GitHub.

Making the GitHub repository private is optional. If you do, authorize Streamlit Community Cloud for private repository access before deploying. Repository visibility and app access are separate choices. CSVs are included for immediate startup; rerun the generation command to recreate them. Streamlit Cloud storage is ephemeral, so SQLite action persistence is intended for local/demo sessions.

## Limitations

The data models demonstrate analytical workflow, not actual Breltz evidence. Some synthetic order records can have immature return windows, product versions are simplified, and retained ROAS is not an incrementality measurement. Gemini output can be unavailable without network/API access; the local fallback remains available.
