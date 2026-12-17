import httpx
import pytest

from providers.fmp import FinancialModelingPrepClient, FMPProviderError


@pytest.mark.asyncio
async def test_fmp_preserves_symbol_currency_and_period_metadata():
    def handler(request):
        endpoint = request.url.path.rsplit("/", 1)[-1]
        if endpoint == "income-statement":
            payload = [{"symbol": "RELIANCE.NS", "date": "2025-03-31", "reportedCurrency": "INR", "period": "FY", "revenue": 100}]
        elif endpoint == "balance-sheet-statement":
            payload = [{"symbol": "RELIANCE.NS", "date": "2025-03-31", "reportedCurrency": "INR", "period": "FY", "totalAssets": 200}]
        else:
            payload = [{"symbol": "RELIANCE.NS", "date": "2025-03-31", "reportedCurrency": "INR", "period": "FY", "freeCashFlow": 25}]
        return httpx.Response(200, json=payload)

    client = FinancialModelingPrepClient(
        api_key="test-key",
        base_url="https://fmp.test/stable",
        transport=httpx.MockTransport(handler),
    )
    result = await client.get_financial_statements("reliance.ns", "annual", 3)

    assert result["status"] == "available"
    assert result["requested_symbol"] == "RELIANCE.NS"
    assert result["currency_policy"] == "reported_currency_as_returned_by_provider"
    assert result["statements"]["income"]["records"][0]["reportedCurrency"] == "INR"


@pytest.mark.asyncio
async def test_fmp_refuses_mismatched_company_statement_data():
    def handler(request):
        return httpx.Response(
            200,
            json=[{"symbol": "TCS.NS", "date": "2025-03-31"}],
        )

    client = FinancialModelingPrepClient(
        api_key="test-key",
        base_url="https://fmp.test/stable",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(FMPProviderError, match="symbol mismatch"):
        await client.get_financial_statements("RELIANCE.NS")


@pytest.mark.asyncio
async def test_fmp_requires_server_side_api_key():
    client = FinancialModelingPrepClient(api_key=None)
    result = await client.get_financial_statements("RELIANCE.NS")
    assert result["status"] == "not_configured"
    assert "FMP_API_KEY" in result["message"]


@pytest.mark.asyncio
async def test_fmp_company_profile_matches_requested_symbol_and_hides_api_key_from_url():
    def handler(request):
        assert "test-key" not in str(request.url)
        assert request.headers.get("apikey") == "test-key"
        return httpx.Response(200, json=[
            {"symbol": "TCS.NS", "companyName": "TCS"},
            {"symbol": "RELIANCE.NS", "companyName": "Reliance Industries"},
        ])

    client = FinancialModelingPrepClient(
        api_key="test-key",
        base_url="https://fmp.test/stable",
        transport=httpx.MockTransport(handler),
    )
    result = await client.get_company_profile("RELIANCE.NS")
    assert result["status"] == "available"
    assert result["profile"]["companyName"] == "Reliance Industries"


@pytest.mark.asyncio
async def test_fmp_stock_news_filters_out_other_symbols_and_sorts_by_date():
    def handler(request):
        assert request.url.path.endswith("/news/stock")
        return httpx.Response(200, json=[
            {"symbol": "RELIANCE.NS", "title": "Older story", "url": "https://news.test/old", "publishedDate": "2026-01-01"},
            {"symbol": "TCS.NS", "title": "Wrong company", "url": "https://news.test/wrong", "publishedDate": "2026-12-01"},
            {"symbol": "RELIANCE.NS", "title": "Newer story", "url": "https://news.test/new", "publishedDate": "2026-02-01"},
        ])

    client = FinancialModelingPrepClient(
        api_key="test-key",
        base_url="https://fmp.test/stable",
        transport=httpx.MockTransport(handler),
    )
    result = await client.get_stock_news("RELIANCE.NS")
    assert result["status"] == "available"
    assert [row["title"] for row in result["items"]] == ["Newer story", "Older story"]


@pytest.mark.asyncio
async def test_fmp_entitlement_errors_are_explicit():
    def handler(request):
        return httpx.Response(403, json={"error": "subscription required"})

    client = FinancialModelingPrepClient(
        api_key="test-key",
        base_url="https://fmp.test/stable",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(FMPProviderError, match="subscription entitlement") as exc:
        await client.get_company_profile("RELIANCE.NS")
    assert exc.value.status_code == 403


def test_fmp_validates_symbol_and_limit():
    client = FinancialModelingPrepClient(api_key="test-key")
    with pytest.raises(ValueError, match="Invalid ticker"):
        client._validate_symbol("../secret")
    with pytest.raises(ValueError, match="limit"):
        import asyncio
        asyncio.run(client.get_financial_statements("RELIANCE.NS", limit=0))
