import os
import re
import time
import requests
from bs4 import BeautifulSoup

# IMPORTANT: put a real email here or SEC may block you
SEC_HEADERS = {
    "User-Agent": "StudentResearchBot/1.0 (contact: npfrostybugle279@gmail.com)",
    "Accept-Encoding": "gzip, deflate",
}

def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def get_cik_for_ticker(ticker: str) -> str:
    """Maps ticker -> CIK using SEC's official mapping file."""
    url = "https://www.sec.gov/files/company_tickers.json"
    r = requests.get(url, headers=SEC_HEADERS, timeout=30)
    r.raise_for_status()
    data = r.json()

    t = ticker.upper()
    for _, row in data.items():
        if row.get("ticker", "").upper() == t:
            return str(row["cik_str"]).zfill(10)

    raise ValueError(f"Ticker not found in SEC mapping: {ticker}")

def get_latest_filing_url(cik: str, form_type: str) -> str:
    """Gets the URL to the most recent filing primary document for a given form."""
    url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    r = requests.get(url, headers=SEC_HEADERS, timeout=30)
    r.raise_for_status()
    sub = r.json()

    recent = sub.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accession_numbers = recent.get("accessionNumber", [])
    primary_docs = recent.get("primaryDocument", [])

    for form, acc, doc in zip(forms, accession_numbers, primary_docs):
        if form == form_type:
            acc_nodash = acc.replace("-", "")
            # CIK in archive path is integer (no leading zeros)
            return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/{doc}"

    raise ValueError(f"No recent {form_type} found for CIK {cik}")

def download_filing_text(ticker: str, form_type: str = "10-K") -> tuple[str, str]:
    cik = get_cik_for_ticker(ticker)
    filing_url = get_latest_filing_url(cik, form_type=form_type)

    time.sleep(0.3)  # be polite to SEC

    r = requests.get(filing_url, headers=SEC_HEADERS, timeout=90)
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "lxml")
    text = soup.get_text(separator=" ")
    return _clean_text(text), form_type

def fetch_and_save(ticker: str, prefer_form: str = "10-K", out_dir: str = "data") -> str:
    """Fetches filing text (10-K preferred, fallback to 10-Q), saves to /data."""
    os.makedirs(out_dir, exist_ok=True)
    t = ticker.upper()

    # Try preferred form, then fallback
    try:
        text, used_form = download_filing_text(t, form_type=prefer_form)
    except Exception:
        text, used_form = download_filing_text(t, form_type="10-Q")

    path = os.path.join(out_dir, f"{t}_{used_form}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)

    return path
