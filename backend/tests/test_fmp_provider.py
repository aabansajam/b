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
async def test_fmp_refuses_mismatched_company_data():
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


def test_fmp_validates_symbol_and_limit():
    client = FinancialModelingPrepClient(api_key="test-key")
    with pytest.raises(ValueError, match="Invalid ticker"):
        client._validate_symbol("../secret")
    with pytest.raises(ValueError, match="limit"):
        client._validate_symbol("RELIANCE.NS")
        import asyncio
        asyncio.run(client.get_financial_statements("RELIANCE.NS", limit=0))
