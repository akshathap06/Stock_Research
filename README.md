# Stock Research Dashboard

A Streamlit-powered stock research tool with a spreadsheet-like interface. Type stock tickers and get live price data, volatility metrics, news summaries, and AI-powered analysis.

## Setup

1. **Install dependencies**:
   ```bash
   cd Table_Stock_Research
   pip install -r requirements.txt
   ```

2. **Configure API keys**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your keys:
   - **OpenAI API key** (required) — get one at https://platform.openai.com/api-keys
   - **Finnhub API key** (optional, improves news coverage) — free at https://finnhub.io/register

3. **Run the app**:
   ```bash
   streamlit run app.py
   ```

## Features

- **Spreadsheet-like table**: type tickers in the first column, data auto-populates
- **Live stock data**: current price, day high/low, 52-week range, volume, market cap, P/E ratio
- **Volatility metrics**: 30-day annualized volatility and beta vs S&P 500
- **AI news panel**: expandable per-stock panel with summarized news, article links, earnings dates, and bull/bear analysis
- **Auto-refresh**: data updates every 5 minutes (configurable)

## API Keys

| Service | Required | Cost | Purpose |
|---------|----------|------|---------|
| OpenAI  | Yes      | Pay-per-use | News summaries, earnings info, stock analysis |
| Finnhub | No       | Free tier | Additional news coverage |
| yfinance| N/A      | Free | Stock prices, historical data, basic news |
