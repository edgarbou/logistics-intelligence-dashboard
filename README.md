# Logistics Intelligence Platform

Unified Streamlit + DuckDB dashboard for the 2024 European e-commerce logistics dataset, with a DeepSeek AI analyst and a Power BI companion report.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# add DEEPSEEK_API_KEY to .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The processed Parquet tables are already included in `data/processed/`, so the app runs without the raw CSV. Rebuild them only if you have the raw CSV and changed the cleaning logic:

```powershell
python scripts\prepare_data.py path\to\raw_data_logistics_dashboard_clean.csv
```

The processed files live in `data/processed/`:

- `shipments.parquet` — one row per fulfillment shipment.
- `contacts.parquet` — one row per shipment/contact reason.
- `concessions.parquet` — one row per shipment/concession reason.
- `quality_report.json` — data-quality checks and source counts.

## Pages

The visible app includes the three pages in `Project.pbix`, Geographic Analysis, Advanced Analytics & Data Explorer, and the AI Assistant:

1. Executive Overview
2. Carrier Performance
3. Defects & Concessions
4. Geographic Analysis
5. Advanced Analytics & Data Explorer
6. AI Assistant

Pages and the global filters are in the left sidebar. The filters expose the Power BI-style controls: PDD date range, country, carrier and volume type.

## AI configuration

`src/chatbot.py` uses the OpenAI SDK against DeepSeek.

- Base URL: `https://api.deepseek.com`
- Key precedence: `DEEPSEEK_API_KEY`, then `OPENAI_API_KEY`
- Default model: `deepseek-chat`
- Optional model overrides: `deepseek-flash`, `deepseek-v4-pro`

The assistant uses structured tools, validated read-only SQL, and aggregated results only.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to <https://share.streamlit.io/> and sign in with GitHub.
3. Choose **New app → Deploy from existing repo**.
4. Select `edgarbou/logistics-intelligence-dashboard`, branch `main`, main file `app.py`.
5. Open **Advanced settings → Secrets** and add:

```toml
DEEPSEEK_API_KEY = "sk-your-deepseek-api-key"
DEEPSEEK_MODEL = "deepseek-chat"
```

6. Deploy. Streamlit installs `requirements.txt` and uses the committed `data/processed/` files.

The `.env` file is not uploaded; Streamlit Cloud secrets replace it in production.

## Power BI source

The Streamlit pages mirror the three pages in `Project.pbix`. The editable `.pbip` project is:

```text
Project.pbip
Project.Report/         # PBIR pages and visuals
Project.SemanticModel/  # TMDL model and DAX measures
```

