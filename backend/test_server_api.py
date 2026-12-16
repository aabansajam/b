import os
import unittest
from fastapi.testclient import TestClient

# Keep database credentials absent in CI so health reports the no-database state.
os.environ.pop("MONGO_URL", None)
os.environ.pop("FMP_API_KEY", None)

from server import app

client = TestClient(app)


class ApplicationReadinessTests(unittest.TestCase):
    def test_health_endpoint_reports_api_and_optional_database(self):
        response = client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["application"], "ok")
        self.assertEqual(payload["database"], "not_configured")

    def test_provider_status_does_not_expose_credentials(self):
        response = client.get("/api/providers/status")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        serialised = str(payload)
        self.assertNotIn("apikey=", serialised)
        self.assertNotIn("secret", serialised.lower())
        fmp = next(item for item in payload["providers"] if item["name"].startswith("Financial Modeling Prep"))
        self.assertEqual(fmp["status"], "credentials_required")

    def test_search_discloses_limited_bundled_universe_without_fmp(self):
        response = client.get("/api/search", params={"q": "Reliance"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["coverage"], "limited_reference_universe")
        self.assertGreaterEqual(len(payload["matches"]), 1)


if __name__ == "__main__":
    unittest.main()
