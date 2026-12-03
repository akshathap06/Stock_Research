# Stock Research Dashboard

**Python · Streamlit · pandas · yfinance · Finnhub · OpenAI**

A spreadsheet-style research tool: type tickers into a table and each row fills in with live prices, risk metrics, deduplicated news, and an AI-written bull/bear summary. Data for every ticker is fetched in parallel, and the dashboard can auto-refresh on a configurable interval (1–10 minutes).

## Features

- **Spreadsheet interface:** add or remove tickers in the first column, and price, day range, 52-week range, volume, market cap and P/E fill in automatically.
- **Risk metrics computed from price history:** 30-day annualized volatility and beta against the S&P 500.
- **Multi-source news:** merges yfinance and Finnhub articles and removes duplicates before summarizing.
- **LLM analysis per ticker:** news summary, upcoming earnings date, and a bull/bear case generated with the OpenAI API.
- **Concurrent fetching:** a `ThreadPoolExecutor` loads all tickers in parallel, so adding more rows doesn't make the table load one at a time.

## How it works

```mermaid
flowchart LR
    T[Ticker table<br/>Streamlit] --> P[ThreadPoolExecutor]
    P --> S[stock_data.py<br/>prices · volatility · beta]
    P --> N[news_service.py<br/>yfinance + Finnhub, deduplicated]
    N --> L[llm_service.py<br/>summary · earnings · bull/bear]
    S --> L
    S & L --> T
```

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit UI, table editing, parallel fetch, auto-refresh |
| `stock_data.py` | Quotes, fundamentals, 30-day annualized volatility, beta vs S&P 500 |
| `news_service.py` | News from yfinance and Finnhub, normalized and deduplicated |
| `llm_service.py` | OpenAI prompts for news summaries, earnings info and analysis |

## Setup

```bash
git clone https://github.com/akshathap06/Stock_Research.git
cd Stock_Research
pip install -r requirements.txt
cp .env.example .env     # add your keys (see below)
streamlit run app.py
```

| Service | Required | Cost | Used for |
| --- | --- | --- | --- |
| OpenAI | Yes | Pay per use | News summaries, earnings info, analysis |
| Finnhub | No | Free tier | Extra news coverage |
| yfinance | No key needed | Free | Prices, history, basic news |

*Not financial advice. This is a research and learning tool.*
