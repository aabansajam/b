import unittest
from unittest.mock import Mock, patch

import market


class MarketDataIntegrityTests(unittest.TestCase):
    def setUp(self):
        market._CACHE.clear()

    def test_quote_is_unavailable_when_provider_has_no_price(self):
        fake = Mock()
        fake.fast_info = {"last_price": None, "previous_close": None}
        with patch("market.yf.Ticker", return_value=fake):
            result = market.get_quote("FAKE.NS")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["price"])
        self.assertIsNone(result["change_pct"])
        self.assertIn("unofficial", result["source"])

    def test_provider_exception_does_not_create_a_quote(self):
        with patch("market.yf.Ticker", side_effect=RuntimeError("network")):
            result = market.get_quote("FAKE.NS")
        self.assertEqual(result["status"], "unavailable")
        self.assertIsNone(result["price"])
        self.assertIn("unavailable", result["message"])

    def test_empty_history_stays_empty(self):
        fake = Mock()
        fake.history.return_value = None
        with patch("market.yf.Ticker", return_value=fake):
            result = market.get_history("FAKE.NS")
        self.assertEqual(result, [])

    def test_valid_quote_is_labeled_unofficial_and_freshness_unknown(self):
        fake = Mock()
        fake.fast_info = {
            "last_price": 105.0, "previous_close": 100.0, "currency": "INR",
            "open": 101.0, "day_high": 106.0, "day_low": 99.0, "last_volume": 5000,
        }
        with patch("market.yf.Ticker", return_value=fake):
            result = market.get_quote("TEST.NS")
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["change_pct"], 5.0)
        self.assertIn("unofficial", result["source"])
        self.assertIn("unknown", result["latency_status"])


if __name__ == "__main__":
    unittest.main()
