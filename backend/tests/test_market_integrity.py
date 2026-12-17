import market


def setup_function():
    market._CACHE.clear()


def test_quote_returns_unavailable_instead_of_synthetic_price(monkeypatch):
    class FakeTicker:
        fast_info = {}

    monkeypatch.delenv("FMP_API_KEY", raising=False)
    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    quote = market.get_quote("TEST.NS")

    assert quote["available"] is False
    assert quote["price"] is None
    assert quote["change_pct"] is None
    assert quote["source"] is None
    assert quote["delay_status"] == "unknown"


def test_yfinance_quote_exposes_provider_and_retrieval_metadata(monkeypatch):
    class FakeTicker:
        fast_info = {
            "last_price": 100.0,
            "previous_close": 95.0,
            "open": 97.0,
            "day_high": 102.0,
            "day_low": 96.0,
            "last_volume": 12345,
        }

    monkeypatch.delenv("FMP_API_KEY", raising=False)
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

    monkeypatch.delenv("FMP_API_KEY", raising=False)
    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    assert market.get_history("TEST.NS", "3mo", "1d") == []


def test_fmp_batch_quote_is_preferred_and_symbol_matched(monkeypatch):
    monkeypatch.setenv("FMP_API_KEY", "test-key")
    def fake_fmp_get(endpoint, params):
        assert endpoint == "batch-quote"
        return [
            {
                "symbol": "TEST.NS",
                "price": 105,
                "previousClose": 100,
                "change": 5,
                "changePercentage": 5,
                "open": 101,
                "dayHigh": 106,
                "dayLow": 99,
                "volume": 1234,
                "currency": "INR",
                "timestamp": 1797500000,
            },
            {"symbol": "OTHER.NS", "price": 999},
        ]
    monkeypatch.setattr(market, "_fmp_get", fake_fmp_get)
    result = market.get_quotes(["TEST.NS"])
    assert result[0]["available"] is True
    assert result[0]["source"] == "Financial Modeling Prep Stable API"
    assert result[0]["price"] == 105.0
    assert result[0]["change_pct"] == 5.0
    assert result[0]["currency"] == "INR"
    assert result[0]["delay_status"] == "unknown"


def test_fmp_history_parses_historical_records(monkeypatch):
    monkeypatch.setenv("FMP_API_KEY", "test-key")
    def fake_fmp_get(endpoint, params):
        assert endpoint == "historical-price-eod/full"
        return {
            "symbol": "TEST.NS",
            "historical": [
                {"date": "2026-12-16", "open": 100, "high": 105, "low": 99, "close": 104, "volume": 1000},
                {"date": "2026-12-15", "open": 98, "high": 101, "low": 97, "close": 100, "volume": 900},
            ],
        }
    monkeypatch.setattr(market, "_fmp_get", fake_fmp_get)
    result = market.get_history("TEST.NS", "1mo", "1d")
    assert [row["date"] for row in result] == ["2026-12-15", "2026-12-16"]
    assert result[0]["source"] == "Financial Modeling Prep Stable API"
    assert result[-1]["close"] == 104


def test_fmp_quote_rejects_mismatched_symbol():
    result = market._fmp_quote("TEST.NS", {"symbol": "OTHER.NS", "price": 100})
    assert result is None



def test_fmp_batch_missing_symbol_falls_back_to_real_yfinance_quote(monkeypatch):
    monkeypatch.setenv("FMP_API_KEY", "test-key")
    monkeypatch.setattr(market, "_fmp_get", lambda endpoint, params: [])
    class FakeTicker:
        fast_info = {"last_price": 50, "previous_close": 49}
    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    result = market.get_quotes(["TEST.NS"])[0]
    assert result["available"] is True
    assert result["price"] == 50
    assert result["source"].startswith("Yahoo Finance")


def test_fmp_historical_response_rejects_symbol_mismatch(monkeypatch):
    monkeypatch.setenv("FMP_API_KEY", "test-key")
    monkeypatch.setattr(
        market,
        "_fmp_get",
        lambda endpoint, params: {
            "symbol": "OTHER.NS",
            "historical": [{"date": "2026-12-16", "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}],
        },
    )
    class FakeTicker:
        def history(self, **kwargs):
            return None
    monkeypatch.setattr(market.yf, "Ticker", lambda symbol: FakeTicker())
    result = market.get_history("TEST.NS", "1mo", "1d")
    assert result == []
