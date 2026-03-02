import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from streamlit_autorefresh import st_autorefresh

from llm_service import get_analysis, get_earnings_info, summarize_news
from news_service import get_news
from stock_data import format_market_cap, get_full_stock_data

load_dotenv()

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Stock Research Dashboard",
    page_icon="📊",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        margin-bottom: 0;
    }
    .sub-header {
        color: #888;
        font-size: 0.95rem;
        margin-top: -10px;
        margin-bottom: 20px;
    }
    .news-article {
        padding: 8px 0;
        border-bottom: 1px solid rgba(128,128,128,0.2);
    }
    .news-article:last-child { border-bottom: none; }
    .news-title { font-weight: 600; }
    .news-meta { font-size: 0.8rem; color: #888; margin-top: 2px; }
    .metric-pos { color: #22c55e; }
    .metric-neg { color: #ef4444; }
    .earnings-card {
        background: rgba(128,128,128,0.08);
        border-radius: 10px;
        padding: 16px;
        margin: 8px 0;
    }
    div[data-testid="stExpander"] details {
        border: 1px solid rgba(128,128,128,0.2);
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar — API keys + settings
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Settings")

    openai_key = st.text_input(
        "OpenAI API Key",
        value=os.getenv("OPENAI_API_KEY", ""),
        type="password",
        help="Required for news summaries and analysis",
    )
    finnhub_key = st.text_input(
        "Finnhub API Key (optional)",
        value=os.getenv("FINNHUB_API_KEY", ""),
        type="password",
        help="Optional — improves news coverage. Free at finnhub.io",
    )

    st.divider()
    refresh_interval = st.selectbox(
        "Auto-refresh interval",
        options=[("Off", 0), ("1 min", 60_000), ("3 min", 180_000), ("5 min", 300_000), ("10 min", 600_000)],
        index=3,
        format_func=lambda x: x[0],
    )
    if refresh_interval[1] > 0:
        st_autorefresh(interval=refresh_interval[1], key="data_refresh")

    if st.button("Clear Cache & Refresh", width="stretch"):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    st.caption("Data: yfinance (free) · News: yfinance + Finnhub · AI: OpenAI GPT-4o")

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.markdown('<p class="main-header">Stock Research Dashboard</p>', unsafe_allow_html=True)
st.markdown(
    f'<p class="sub-header">Last updated: {datetime.now().strftime("%b %d, %Y  %I:%M:%S %p")}</p>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state — ticker list
# ---------------------------------------------------------------------------
if "tickers" not in st.session_state:
    st.session_state.tickers = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]

# ---------------------------------------------------------------------------
# Ticker input
# ---------------------------------------------------------------------------
col_input, col_add = st.columns([4, 1])
with col_input:
    new_ticker = st.text_input(
        "Add a stock ticker",
        placeholder="e.g. TSLA, META, JPM …",
        label_visibility="collapsed",
    )
with col_add:
    if st.button("Add Ticker", width="stretch"):
        cleaned = new_ticker.strip().upper()
        if cleaned and cleaned not in st.session_state.tickers:
            st.session_state.tickers.append(cleaned)
            st.rerun()
        elif cleaned in st.session_state.tickers:
            st.toast(f"{cleaned} is already in the list")

# Chip-style display of current tickers with remove buttons
if st.session_state.tickers:
    cols = st.columns(min(len(st.session_state.tickers), 10))
    remove_idx = None
    for i, t in enumerate(st.session_state.tickers):
        with cols[i % len(cols)]:
            if st.button(f"✕ {t}", key=f"rm_{t}", width="stretch"):
                remove_idx = i
    if remove_idx is not None:
        st.session_state.tickers.pop(remove_idx)
        st.rerun()

st.divider()

# ---------------------------------------------------------------------------
# Fetch data in parallel
# ---------------------------------------------------------------------------
if not st.session_state.tickers:
    st.info("Add a ticker above to get started.")
    st.stop()


@st.cache_data(ttl=300, show_spinner="Fetching stock data…")
def fetch_all_data(tickers: tuple) -> dict:
    results = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(get_full_stock_data, t): t for t in tickers}
        for future in as_completed(futures):
            t = futures[future]
            try:
                results[t] = future.result()
            except Exception:
                results[t] = None
    return results


all_data = fetch_all_data(tuple(st.session_state.tickers))

# Build display table
rows = []
for ticker in st.session_state.tickers:
    data = all_data.get(ticker)
    if data:
        rows.append(data)
    else:
        rows.append({"Ticker": ticker, "Price": None})

df = pd.DataFrame(rows)

display_cols = [
    "Ticker", "Price", "Day High", "Day Low",
    "52W High", "52W Low", "Volume", "Market Cap",
    "P/E Ratio", "30d Volatility", "Beta",
]
for c in display_cols:
    if c not in df.columns:
        df[c] = None
df = df[display_cols]

# ---------------------------------------------------------------------------
# Format the dataframe for display
# ---------------------------------------------------------------------------
format_df = df.copy()
for col in ["Price", "Day High", "Day Low", "52W High", "52W Low"]:
    if col in format_df.columns:
        format_df[col] = format_df[col].apply(
            lambda x: f"${x:,.2f}" if pd.notna(x) else "—"
        )
for col in ["P/E Ratio", "Beta"]:
    if col in format_df.columns:
        format_df[col] = format_df[col].apply(
            lambda x: f"{x:.2f}" if pd.notna(x) else "—"
        )

if "Volume" in format_df.columns:
    format_df["Volume"] = format_df["Volume"].apply(
        lambda x: f"{int(x):,}" if pd.notna(x) else "—"
    )

if "Market Cap" in format_df.columns:
    format_df["Market Cap"] = df["Market Cap"].apply(format_market_cap)

if "30d Volatility" in format_df.columns:
    format_df["30d Volatility"] = format_df["30d Volatility"].apply(
        lambda x: f"{x}%" if x != "—" and pd.notna(x) else "—"
    )

# Display as a styled table
st.dataframe(
    format_df,
    width="stretch",
    hide_index=True,
    height=min(45 * len(format_df) + 50, 600),
)

# ---------------------------------------------------------------------------
# Expandable news / analysis panels per ticker
# ---------------------------------------------------------------------------
st.markdown("### Research Panels")
st.caption("Expand a ticker below to see AI-powered news summaries, articles, earnings info, and analysis.")

for ticker in st.session_state.tickers:
    data = all_data.get(ticker)
    if data is None:
        with st.expander(f"**{ticker}** — data unavailable"):
            st.warning(f"Could not fetch data for {ticker}. Check that the ticker is valid.")
        continue

    price_str = f"${data.get('Price', 0):,.2f}" if data.get("Price") else "N/A"
    with st.expander(f"**{ticker}**  ·  {price_str}"):
        if not openai_key:
            st.warning("Enter your OpenAI API key in the sidebar to enable AI-powered analysis.")

        # Fetch news
        articles = get_news(ticker, finnhub_key if finnhub_key else None)

        tab_news, tab_analysis, tab_earnings = st.tabs(["News", "Analysis", "Earnings & Filings"])

        # ---- News tab ----
        with tab_news:
            if openai_key and articles:
                with st.spinner("Generating summary…"):
                    summary = summarize_news(ticker, [dict(a) for a in articles], openai_key)
                st.markdown(f"**AI Summary**\n\n{summary}")
                st.divider()

            if articles:
                st.markdown(f"**Recent Articles** ({len(articles)})")
                for article in articles:
                    date_str = f" · {article['date']}" if article.get("date") else ""
                    source_str = f" · {article['source']}" if article.get("source") else ""
                    url = article.get("url", "")

                    st.markdown(
                        f'<div class="news-article">'
                        f'<div class="news-title">'
                        f'{"<a href=" + chr(34) + url + chr(34) + " target=" + chr(34) + "_blank" + chr(34) + ">" + article["title"] + "</a>" if url else article["title"]}'
                        f'</div>'
                        f'<div class="news-meta">{source_str}{date_str}</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No recent news articles found.")

        # ---- Analysis tab ----
        with tab_analysis:
            if openai_key:
                with st.spinner("Generating analysis…"):
                    analysis = get_analysis(ticker, dict(data), openai_key)
                st.markdown(analysis)
            else:
                st.info("Enter your OpenAI API key in the sidebar to see AI analysis.")

        # ---- Earnings tab ----
        with tab_earnings:
            if openai_key:
                with st.spinner("Looking up earnings info…"):
                    earnings = get_earnings_info(ticker, openai_key)

                if "error" not in earnings:
                    st.markdown(
                        f'<div class="earnings-card">'
                        f'<strong>{earnings.get("company_name", ticker)}</strong><br>'
                        f'Next Earnings: <strong>{earnings.get("next_earnings_date", "Unknown")}</strong><br>'
                        f'Last Quarter Reported: {earnings.get("last_quarter_reported", "Unknown")}<br>'
                        f'CIK: {earnings.get("cik", "Unknown")}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

                    col1, col2 = st.columns(2)
                    with col1:
                        url_q = earnings.get("edgar_filings_url", "")
                        if url_q:
                            st.link_button("📄 10-Q Quarterly Filings (SEC)", url_q, width="stretch")
                    with col2:
                        url_k = earnings.get("annual_filings_url", "")
                        if url_k:
                            st.link_button("📄 10-K Annual Filings (SEC)", url_k, width="stretch")
                else:
                    st.error(f"Could not retrieve earnings info: {earnings['error']}")
            else:
                st.info("Enter your OpenAI API key in the sidebar to see earnings info.")
