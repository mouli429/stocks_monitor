# Stocks Monitor (India)

A minimal Flask web app to track Indian stocks (NSE/BSE), show latest prices, and estimate market sentiment from recent news headlines.

## Features
- Track tickers (e.g., INFY.NS, TCS.NS). If you omit the suffix, `.NS` is assumed.
- Show latest price and intraday change via Yahoo Finance (yfinance)
- Fetch recent headlines via Google News RSS and compute sentiment using NLTK/VADER
- Lightweight SQLite storage for tracked symbols and a small price cache

## Setup (macOS / zsh)

```zsh
cd /Users/mouli/projects/stocks_monitor
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python monitor.py  # http://127.0.0.1:6000 (default)
```

Tip: On first sentiment use, NLTK will download the `vader_lexicon` automatically.

## Usage
- Home page: add tickers and view list with price, % change, and an aggregate sentiment score
- Click a symbol to see details with recent headlines and sentiment
- Remove a symbol with the Remove button

Open http://127.0.0.1:6000

To change the port, set the PORT environment variable, e.g.:

```zsh
PORT=7000 python monitor.py
```

## Notes and limits
- Data sources: Yahoo Finance, Google News RSS; availability and rate limits may vary
- Sentiment is a rough heuristic based on headlines; treat it as directional, not definitive
- SQLite DB is stored in `instance/stocks.db` and created automatically

## Future enhancements
- Background scheduler to refresh data periodically
- Company name auto-resolution and better news queries
- Charts for historical price
- API endpoints for JSON consumers
