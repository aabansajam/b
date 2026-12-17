import math

import analysis


def test_ema_series_uses_sma_seed_and_recurses():
    values = [1, 2, 3, 4, 5]
    result = analysis._ema_series(values, 3)
    assert result[:2] == [None, None]
    assert result[2] == 2
    alpha = 2 / 4
    assert math.isclose(result[3], 4 * alpha + 2 * (1 - alpha))


def test_bollinger_bands_use_population_standard_deviation():
    result = analysis._bollinger([1, 2, 3, 4], period=4)
    assert result["middle"] == 2.5
    assert math.isclose(result["upper"], 2.5 + 2 * math.sqrt(1.25))
    assert math.isclose(result["lower"], 2.5 - 2 * math.sqrt(1.25))


def test_macd_returns_values_after_signal_warmup():
    closes = [100 + index for index in range(60)]
    result = analysis._macd(closes)
    assert result["line"] is not None
    assert result["signal"] is not None
    assert result["histogram"] is not None
    assert result["line"] > 0


def test_technical_signal_returns_indicators_and_provider_source(monkeypatch):
    rows = [
        {
            "date": f"2026-01-{(index % 28) + 1:02d}",
            "close": float(100 + index),
            "volume": 1000 + index * 10,
            "source": "test provider",
        }
        for index in range(60)
    ]
    monkeypatch.setattr(analysis, "get_history", lambda *args, **kwargs: rows)
    result = analysis.technical_signal("TEST.NS")

    assert result["status"] == "available"
    assert result["source"] == "test provider"
    assert result["macd"]["line"] is not None
    assert result["bollinger_bands"]["upper"] > result["bollinger_bands"]["middle"]
    assert result["volume_average_20"] is not None


def test_technical_signal_does_not_score_insufficient_history(monkeypatch):
    rows = [{"close": float(100 + i), "volume": 1000, "source": "test"} for i in range(20)]
    monkeypatch.setattr(analysis, "get_history", lambda *args, **kwargs: rows)
    result = analysis.technical_signal("TEST.NS")
    assert result["status"] == "insufficient_data"
    assert result["verdict"] == "INSUFFICIENT DATA"
    assert result["score"] is None



def test_technical_signal_exposes_observed_20_session_high_and_low(monkeypatch):
    rows = [
        {
            "date": f"2026-11-{index + 1:02d}",
            "open": 100 + index,
            "high": 105 + index,
            "low": 95 + index,
            "close": 102 + index,
            "volume": 1000 + index,
            "source": "test provider",
        }
        for index in range(60)
    ]
    monkeypatch.setattr(analysis, "get_history", lambda *args, **kwargs: rows)
    result = analysis.technical_signal("TEST.NS")
    assert result["recent_20d_low"] == 135
    assert result["recent_20d_high"] == 164
