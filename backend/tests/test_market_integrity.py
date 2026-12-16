import market


def setup_function():
    market._CACHE.clear()


def test_quote_returns_unavailable_instead_of_synthetic_price(monkeypatch):
    class FakeTicker:
        fast_info = {}

    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    quote = market.get_quote("TEST.NS")

    assert quote["available"] is False
    assert quote["price"] is None
    assert quote["change_pct"] is None
    assert quote["source"] is None
    assert quote["delay_status"] == "unknown"


def test_quote_exposes_provider_and_retrieval_metadata(monkeypatch):
    class FakeTicker:
        fast_info = {
            "last_price": 100.0,
            "previous_close": 95.0,
            "open": 97.0,
            "day_high": 102.0,
            "day_low": 96.0,
            "last_volume": 12345,
        }

    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    quote = market.get_quote("TEST.NS")

    assert quote["available"] is True
    assert quote["price"] == 100.0
    assert quote["change"] == 5.0
    assert quote["change_pct"] == 5.2632
    assert quote["source"].startswith("Yahoo Finance")
    assert quote["retrieved_at"]
    assert quote["market_timestamp"] is None
    assert quote["delay_status"] == "unknown"


def test_history_failure_returns_empty_list(monkeypatch):
    class FakeTicker:
        def history(self, **kwargs):
            raise RuntimeError("provider unavailable")

    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    assert market.get_history("TEST.NS", "3mo", "1d") == []
