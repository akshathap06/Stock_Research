import json

import streamlit as st
from openai import OpenAI


def _get_client(api_key: str) -> OpenAI:
    return OpenAI(api_key=api_key)


@st.cache_data(ttl=900, show_spinner=False)
def summarize_news(ticker: str, articles: list[dict], api_key: str) -> str:
    """Use GPT-4o to summarize recent news articles for a stock."""
    if not articles:
        return "No recent news articles found."

    articles_text = "\n".join(
        f"- [{a['date']}] {a['title']} (Source: {a['source']})"
        for a in articles[:15]
    )

    try:
        client = _get_client(api_key)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a concise financial news analyst. Summarize the key "
                        "themes and important developments from these news articles about "
                        f"{ticker}. Be specific about facts and numbers. Keep it to 3-4 sentences."
                    ),
                },
                {"role": "user", "content": articles_text},
            ],
            temperature=0.3,
            max_tokens=300,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error generating summary: {e}"


@st.cache_data(ttl=3600, show_spinner=False)
def get_earnings_info(ticker: str, api_key: str) -> dict:
    """Use GPT-4o to find earnings info and construct SEC EDGAR links."""
    try:
        client = _get_client(api_key)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a financial data assistant. Return valid JSON only, no markdown fences. "
                        "Provide the following for the given stock ticker:\n"
                        "1. The company's official name\n"
                        "2. The CIK number (SEC identifier)\n"
                        "3. The approximate next earnings date if known\n"
                        "4. The most recent fiscal quarter reported\n\n"
                        "Return JSON with keys: company_name, cik, next_earnings_date, last_quarter_reported. "
                        "Use null for unknown values."
                    ),
                },
                {"role": "user", "content": f"Ticker: {ticker}"},
            ],
            temperature=0.1,
            max_tokens=200,
        )

        text = response.choices[0].message.content.strip()
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(text)

        cik = data.get("cik")
        if cik:
            cik_str = str(cik).zfill(10)
            data["edgar_filings_url"] = (
                f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"
                f"&CIK={cik_str}&type=10-Q&dateb=&owner=include&count=10"
            )
            data["annual_filings_url"] = (
                f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany"
                f"&CIK={cik_str}&type=10-K&dateb=&owner=include&count=10"
            )
        return data
    except Exception as e:
        return {"error": str(e)}


@st.cache_data(ttl=900, show_spinner=False)
def get_analysis(ticker: str, stock_data: dict, api_key: str) -> str:
    """Generate a brief bull/bear analysis for a stock using GPT-4o."""
    data_summary = "\n".join(
        f"  {k}: {v}" for k, v in stock_data.items()
        if v is not None and k != "Ticker"
    )

    try:
        client = _get_client(api_key)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a stock analyst. Given the current data for a stock, "
                        "provide a brief bull case (2-3 sentences) and bear case (2-3 sentences). "
                        "Be specific and reference the actual numbers provided. "
                        "Format as:\n**Bull Case:** ...\n**Bear Case:** ..."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Ticker: {ticker}\nCurrent Data:\n{data_summary}",
                },
            ],
            temperature=0.4,
            max_tokens=400,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Error generating analysis: {e}"
