# Stock Research Dashboard

A compact Streamlit workspace for comparing market data, recent news, volatility metrics, and optional LLM-assisted research across a list of stock tickers.

## Problem

Basic research often requires switching between quote tables, news feeds, filings, and narrative analysis. This project puts those views in one table-first interface while keeping the underlying data sources visible.

## What it does

- Fetches quote, fundamental, and recent-history data through `yfinance`.
- Computes 30-day annualized volatility from daily returns.
- Retrieves recent news from yfinance and, optionally, Finnhub.
- Fetches multiple tickers concurrently and caches results for five minutes.
- Uses OpenAI, when configured, for news summaries and bull/bear narratives.
- Presents links to SEC filing searches using a CIK returned by the configured model.

LLM-generated earnings dates and identifiers can be wrong. Verify them against SEC filings or issuer communications before relying on them.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit UI] --> DATA[stock_data.py]
    UI --> NEWS[news_service.py]
    UI --> LLM[llm_service.py]
    DATA --> YF[yfinance]
    NEWS --> YF
    NEWS --> FH[Finnhub optional]
    LLM --> OA[OpenAI optional]
```

## Stack

Python, Streamlit, pandas, yfinance, OpenAI SDK, requests, and python-dotenv.

## Setup

```bash
git clone https://github.com/akshathap06/Stock_Research.git
cd Stock_Research
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

## Environment variables

```env
OPENAI_API_KEY=
FINNHUB_API_KEY=
```

Market data and yfinance news work without these keys. OpenAI enables generated summaries and analysis; Finnhub adds another news source.

## Usage

1. Add or remove ticker symbols in the main view.
2. Review the comparison table.
3. Expand a ticker to inspect news, analysis, and filing links.
4. Configure or disable automatic refresh in the sidebar.

## Repository structure

```text
app.py           Streamlit application and concurrent orchestration
stock_data.py    Market-data retrieval and calculations
news_service.py  yfinance and optional Finnhub news retrieval
llm_service.py   Optional OpenAI summaries and structured responses
```

## Engineering tradeoffs

- Threaded retrieval reduces multi-ticker wait time but still depends on third-party rate limits.
- Streamlit caching improves responsiveness but means values may be several minutes old.
- Keys entered in the sidebar stay in the running Streamlit session; a shared deployment needs stronger secret handling and access control.
- The LLM provides narrative assistance, not a validated financial forecast.

## Testing

```bash
python -m compileall -q app.py stock_data.py news_service.py llm_service.py
```

The repository does not yet have an automated behavioral test suite. Network-source adapters and calculation functions are the next testing priority.

## Known limitations

- Third-party data can be delayed, incomplete, or rate-limited.
- No portfolio accounting, order execution, backtesting, or alerting is implemented.
- SEC links depend on an LLM-produced identifier and require manual verification.
- No authentication is included for hosted deployments.

## Demo

Capture the comparison table with one research panel expanded. Recommended path: `docs/images/research-dashboard.png`. Avoid showing API keys or personally identifying browser content.

## Future work

- Resolve CIK and filing data directly from SEC submissions data.
- Add unit tests with recorded provider responses.
- Add explicit data timestamps and source-level error indicators.
- Add CSV export for the visible comparison table.

## License

No license has been selected. All rights remain with the repository owner until one is added.

This project is for research and education and is not financial advice.

