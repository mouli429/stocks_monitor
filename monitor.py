from __future__ import annotations

import os
from typing import List, Dict
from flask import Flask, render_template, request, redirect, url_for, flash

import db_stocks
import market
import news


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "dev"),
    )

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    def db_path() -> str:
        return os.path.join(app.instance_path, "stocks.db")

    @app.before_first_request
    def _init_db() -> None:
        db_stocks.init_db(db_path())

    @app.get("/")
    def index():
        # List tracked stocks + fetch latest price and quick sentiment
        tracked = db_stocks.list_stocks(db_path())
        data: List[Dict] = []
        for t in tracked:
            symbol = t["symbol"]
            # Price: cached 60s
            cached = db_stocks.get_cached_price(db_path(), symbol, ttl_seconds=60)
            if cached is None:
                try:
                    p = market.fetch_price(symbol)
                    db_stocks.set_cached_price(db_path(), symbol, p["price"], p["change_pct"], p["currency"])
                    price = p
                except Exception:
                    price = {"symbol": symbol, "price": 0.0, "change_pct": 0.0, "currency": "INR"}
            else:
                price = cached
            # Sentiment: cached in-memory 5 min via news module
            n = news.fetch_news_and_sentiment(symbol, max_items=5, ttl_seconds=300)
            data.append({
                "symbol": market.normalize_symbol(symbol),
                "price": round(price["price"], 2),
                "change_pct": price["change_pct"],
                "currency": price["currency"],
                "sentiment": n["sentiment"],
            })
        return render_template("index.html", stocks=tracked, data=data)

    @app.post("/add")
    def add_stock():
        symbol = (request.form.get("symbol") or "").strip().upper()
        if not symbol:
            flash("Symbol is required", "error")
            return redirect(url_for("index"))
        norm = market.normalize_symbol(symbol)
        ok = db_stocks.add_stock(db_path(), norm)
        if not ok:
            flash("Stock already tracked or invalid.", "error")
        else:
            flash(f"Added {norm}", "success")
        return redirect(url_for("index"))

    @app.post("/remove/<symbol>")
    def remove_stock(symbol: str):
        db_stocks.remove_stock(db_path(), symbol)
        flash(f"Removed {symbol}", "success")
        return redirect(url_for("index"))

    @app.get("/stock/<symbol>")
    def stock_detail(symbol: str):
        norm = market.normalize_symbol(symbol)
        # Fresh-ish price (up to 60s old)
        price = db_stocks.get_cached_price(db_path(), norm, ttl_seconds=60)
        if price is None:
            try:
                p = market.fetch_price(norm)
                db_stocks.set_cached_price(db_path(), norm, p["price"], p["change_pct"], p["currency"])
                price = p
            except Exception:
                price = None
        # News + sentiment
        n = news.fetch_news_and_sentiment(norm, max_items=10, ttl_seconds=300)
        return render_template("stock.html", symbol=norm, price=price, news=n)

    return app


if __name__ == "__main__":
    app = create_app()
    # Default to port 6000; allow override via PORT env var
    port = int(os.environ.get("PORT", 7000))
    app.run(debug=True, port=port)
