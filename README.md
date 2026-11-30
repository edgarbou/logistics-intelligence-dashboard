# Logistics Intelligence Platform

Unified Streamlit + DuckDB dashboard for the 2024 European e-commerce logistics dataset, with a DeepSeek AI analyst and a Power BI companion report.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# add DEEPSEEK_API_KEY to .env
.\.venv\Scripts\python.exe scripts\prepare_data.py
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The processed Parquet tables live in `data/processed/`:

- `shipments.parquet` — one row per fulfillment shipment.
- `contacts.parquet` — one row per shipment/contact reason.
- `concessions.parquet` — one row per shipment/concession reason.
- `quality_report.json` — data-quality checks and source counts.

## Pages

The visible app mirrors the three pages in `Project.pbix` and adds the AI Assistant:

1. Executive Overview
2. Carrier Performance
3. Defects & Concessions
4. AI Assistant

The sidebar exposes the Power BI-style filters: PDD date range, country, carrier and volume type.

## AI configuration

`src/chatbot.py` uses the OpenAI SDK against DeepSeek.

- Base URL: `https://api.deepseek.com`
- Key precedence: `DEEPSEEK_API_KEY`, then `OPENAI_API_KEY`
- Default model: `deepseek-chat`
- Optional model overrides: `deepseek-flash`, `deepseek-v4-pro`

The assistant uses structured tools, validated read-only SQL, and aggregated results only.

## Power BI source

The Streamlit pages mirror the three pages in `Project.pbix`. The editable `.pbip` project is:

```text
Project.pbip
Project.Report/         # PBIR pages and visuals
Project.SemanticModel/  # TMDL model and DAX measures
```

