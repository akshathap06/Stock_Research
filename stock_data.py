import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=300, show_spinner=False)
def get_stock_data(ticker: str) -> dict | None:
    """Fetch current snapshot data for a ticker via yfinance."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        if not info or info.get("regularMarketPrice") is None:
            fast = stock.fast_info
            if not hasattr(fast, "last_price") or fast.last_price is None:
                return None
            return {
                "Ticker": ticker.upper(),
                "Price": _safe(fast, "last_price"),
                "Day High": _safe(fast, "day_high"),
                "Day Low": _safe(fast, "day_low"),
                "52W High": _safe(fast, "year_high"),
                "52W Low": _safe(fast, "year_low"),
                "Volume": _safe_int(fast, "last_volume"),
                "Market Cap": _safe(fast, "market_cap"),
                "P/E Ratio": None,
            }

        return {
            "Ticker": ticker.upper(),
            "Price": info.get("regularMarketPrice") or info.get("currentPrice"),
            "Day High": info.get("dayHigh"),
            "Day Low": info.get("dayLow"),
            "52W High": info.get("fiftyTwoWeekHigh"),
            "52W Low": info.get("fiftyTwoWeekLow"),
            "Volume": info.get("volume"),
            "Market Cap": info.get("marketCap"),
            "P/E Ratio": info.get("trailingPE"),
        }
    except Exception:
        return None


def _safe(obj, attr):
    try:
        val = getattr(obj, attr, None)
        return round(float(val), 2) if val is not None else None
    except (TypeError, ValueError):
        return None


def _safe_int(obj, attr):
    try:
        val = getattr(obj, attr, None)
        return int(val) if val is not None else None
    except (TypeError, ValueError):
        return None


@st.cache_data(ttl=300, show_spinner=False)
def get_volatility(ticker: str) -> dict:
    """Calculate 30-day and 90-day annualized volatility from historical data."""
    result = {"30d Volatility": None, "90d Volatility": None}
    try:
        hist = yf.download(ticker, period="6mo", interval="1d", progress=False, auto_adjust=True)
        if hist.empty or len(hist) < 30:
            return result

        close = hist["Close"].squeeze()
        log_returns = np.log(close / close.shift(1)).dropna()

        if len(log_returns) >= 30:
            vol_30 = log_returns.tail(30).std() * np.sqrt(252)
            result["30d Volatility"] = round(float(vol_30) * 100, 2)

        if len(log_returns) >= 90:
            vol_90 = log_returns.tail(90).std() * np.sqrt(252)
            result["90d Volatility"] = round(float(vol_90) * 100, 2)

    except Exception:
        pass
    return result


@st.cache_data(ttl=300, show_spinner=False)
def get_beta(ticker: str) -> float | None:
    """Calculate beta against S&P 500 (SPY) using 1 year of daily returns."""
    try:
        data = yf.download([ticker, "SPY"], period="1y", interval="1d", progress=False, auto_adjust=True)
        if data.empty:
            return None

        close = data["Close"]
        if isinstance(close.columns, pd.MultiIndex):
            close.columns = close.columns.get_level_values(-1)

        if ticker.upper() not in close.columns or "SPY" not in close.columns:
            return None

        returns = close.pct_change().dropna()
        if len(returns) < 60:
            return None

        stock_ret = returns[ticker.upper()]
        market_ret = returns["SPY"]

        covariance = stock_ret.cov(market_ret)
        market_var = market_ret.var()

        if market_var == 0:
            return None

        beta = covariance / market_var
        return round(float(beta), 2)
    except Exception:
        return None


def get_full_stock_data(ticker: str) -> dict | None:
    """Fetch all stock data: price snapshot + volatility + beta."""
    base = get_stock_data(ticker)
    if base is None:
        return None

    vol = get_volatility(ticker)
    beta = get_beta(ticker)

    base["30d Volatility"] = vol.get("30d Volatility")
    base["Beta"] = beta
    return base


def format_market_cap(val) -> str:
    """Format market cap into human-readable string."""
    if val is None:
        return "N/A"
    if val >= 1e12:
        return f"${val / 1e12:.2f}T"
    if val >= 1e9:
        return f"${val / 1e9:.2f}B"
    if val >= 1e6:
        return f"${val / 1e6:.2f}M"
    return f"${val:,.0f}"
