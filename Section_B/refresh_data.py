"""
Save backup copies of the data into the data/ folder.

Run once before submitting (needs internet):
    python refresh_data.py

The website still downloads fresh data when it starts. These saved copies are only
used if a live download fails, so the site keeps working offline.
"""

from utils.config import get_finnhub_key
from utils.news import load_news, load_quotes
from utils.portfolio import load_prices


def main():
    prices, source = load_prices()
    print(f"Sector prices: {len(prices)} months saved ({source})")

    key = get_finnhub_key()
    if not key:
        print("No FINNHUB_API_KEY in .env, so news and quotes were skipped.")
        return
    news, source = load_news(key)
    print(f"News: {len(news)} headlines saved ({source})")
    quotes, source = load_quotes(key)
    print(f"Quotes: {len(quotes)} sector ETFs saved ({source})")


if __name__ == "__main__":
    main()
