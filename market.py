from __future__ import annotations

from typing import Dict, Optional, Tuple
import math

import yfinance as yf


def normalize_symbol(symbol: str) -> str:
    s = symbol.upper().strip()
    if s.endswith('.NS') or s.endswith('.BSE'):
        return s
    # Default to NSE if not specified
    return f"{s}.NS"


def fetch_price(symbol: str) -> Dict:
    """Fetch latest price and change percentage using yfinance.
    Returns dict: { symbol, price, change_pct, currency }
    """
    sym = normalize_symbol(symbol)
    t = yf.Ticker(sym)

    # Try fast_info first (new yfinance), then fallback to info/history
    price = None
    currency = None
    change_pct = None

    try:
        fi = getattr(t, 'fast_info', None)
        if fi:
            price = fi.get('last_price') or fi.get('lastPrice') or fi.get('last')
            prev_close = fi.get('previous_close') or fi.get('previousClose')
            currency = fi.get('currency')
            if price is not None and prev_close:
                change_pct = ((price - prev_close) / prev_close) * 100.0
    except Exception:
        pass

    if price is None:
        try:
            info = t.info
            price = info.get('regularMarketPrice') or info.get('currentPrice')
            prev_close = info.get('regularMarketPreviousClose') or info.get('previousClose')
            currency = info.get('currency')
            if price is not None and prev_close:
                change_pct = ((price - prev_close) / prev_close) * 100.0
        except Exception:
            pass

    if price is None:
        try:
            hist = t.history(period='1d', interval='1m')
            if not hist.empty:
                price = float(hist['Close'].iloc[-1])
                prev_close = float(hist['Close'].iloc[0])
                if prev_close:
                    change_pct = ((price - prev_close) / prev_close) * 100.0
            if currency is None:
                # best-effort guess
                currency = 'INR'
        except Exception:
            pass

    if price is None:
        raise RuntimeError(f"Unable to fetch price for {sym}")

    return {
        'symbol': sym,
        'price': float(price),
        'change_pct': float(change_pct) if change_pct is not None else 0.0,
        'currency': currency or 'INR',
    }
