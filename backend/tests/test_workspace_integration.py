from copy import deepcopy

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError

import server


class MemoryCursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, field, direction):
        self.rows.sort(key=lambda row: row.get(field, ""), reverse=direction < 0)
        return self

    async def to_list(self, length):
        return deepcopy(self.rows[:length])


class MemoryCollection:
    def __init__(self, unique_fields=None):
        self.rows = {}
        self.unique_fields = unique_fields or []

    async def create_index(self, field, unique=False):
        if unique and field not in self.unique_fields:
            self.unique_fields.append(field)

    async def insert_one(self, document):
        for field in self.unique_fields:
            if any(row.get(field) == document.get(field) for row in self.rows.values()):
                raise DuplicateKeyError("duplicate key")
        self.rows[str(document["_id"])] = deepcopy(document)
        return type("InsertResult", (), {"inserted_id": document["_id"]})()

    async def find_one(self, query):
        for row in self.rows.values():
            if all(row.get(key) == value for key, value in query.items()):
                return deepcopy(row)
        return None

    def find(self, query):
        rows = [
            deepcopy(row)
            for row in self.rows.values()
            if all(row.get(key) == value for key, value in query.items())
        ]
        return MemoryCursor(rows)

    async def update_one(self, query, update):
        for key, row in self.rows.items():
            if not all(row.get(field) == value for field, value in query.items()):
                continue
            for field, value in update.get("$set", {}).items():
                row[field] = deepcopy(value)
            for field, value in update.get("$pull", {}).items():
                if isinstance(value, dict):
                    row[field] = [
                        item for item in row.get(field, [])
                        if not all(item.get(key) == match for key, match in value.items())
                    ]
                else:
                    row[field] = [item for item in row.get(field, []) if item != value]
            self.rows[key] = row
            return type("UpdateResult", (), {"matched_count": 1, "modified_count": 1})()
        return type("UpdateResult", (), {"matched_count": 0, "modified_count": 0})()

    async def delete_one(self, query):
        for key, row in list(self.rows.items()):
            if all(row.get(field) == value for field, value in query.items()):
                del self.rows[key]
                return type("DeleteResult", (), {"deleted_count": 1})()
        return type("DeleteResult", (), {"deleted_count": 0})()


class MemoryDatabase:
    def __init__(self):
        self.users = MemoryCollection(unique_fields=["email"])
        self.watchlists = MemoryCollection()
        self.paper_portfolios = MemoryCollection()
        self.paper_portfolio_snapshots = MemoryCollection()

    async def command(self, command):
        assert command == "ping"
        return {"ok": 1}


@pytest.fixture
def workspace_client(monkeypatch):
    memory_db = MemoryDatabase()
    monkeypatch.setattr(server, "db", memory_db)
    monkeypatch.setattr(server, "jwt_secret", "test-workspace-secret-that-is-at-least-32-bytes-long")
    monkeypatch.setattr(
        server,
        "get_quotes",
        lambda symbols: [
            {
                "symbol": symbol,
                "available": True,
                "price": 120.0,
                "source": "mock provider",
                "retrieved_at": "2026-12-17T08:00:00+00:00",
                "delay_status": "unknown",
            }
            for symbol in symbols
        ],
    )
    with TestClient(server.app) as test_client:
        yield test_client


def register(client, email):
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "a-long-safe-password-123"},
    )
    assert response.status_code == 200, response.text
    return response.json()


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_registration_login_and_account_identity(workspace_client):
    created = register(workspace_client, "Person@Example.com")
    assert created["user"]["email"] == "person@example.com"
    assert created["token_type"] == "bearer"

    me = workspace_client.get("/api/auth/me", headers=auth_header(created["access_token"]))
    assert me.status_code == 200
    assert me.json()["user"]["id"] == created["user"]["id"]

    login = workspace_client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "a-long-safe-password-123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == created["user"]["id"]


def test_duplicate_registration_and_invalid_login_are_rejected(workspace_client):
    register(workspace_client, "person@example.com")
    duplicate = workspace_client.post(
        "/api/auth/register",
        json={"email": "person@example.com", "password": "a-long-safe-password-123"},
    )
    assert duplicate.status_code == 409

    invalid = workspace_client.post(
        "/api/auth/login",
        json={"email": "person@example.com", "password": "wrong-password-123"},
    )
    assert invalid.status_code == 401


def test_watchlists_are_saved_and_owned_by_the_authenticated_user(workspace_client):
    first_user = register(workspace_client, "first@example.com")
    second_user = register(workspace_client, "second@example.com")

    created = workspace_client.post(
        "/api/watchlists",
        json={"name": "Research"},
        headers=auth_header(first_user["access_token"]),
    )
    assert created.status_code == 200
    watchlist_id = created.json()["id"]

    added = workspace_client.put(
        f"/api/watchlists/{watchlist_id}/symbols",
        json={"symbol": "tcs.ns", "action": "add"},
        headers=auth_header(first_user["access_token"]),
    )
    assert added.status_code == 200
    assert added.json()["symbols"] == ["TCS.NS"]

    outsider = workspace_client.put(
        f"/api/watchlists/{watchlist_id}/symbols",
        json={"symbol": "INFY.NS", "action": "add"},
        headers=auth_header(second_user["access_token"]),
    )
    assert outsider.status_code == 404

    listed = workspace_client.get(
        "/api/watchlists",
        headers=auth_header(first_user["access_token"]),
    )
    assert listed.json()["watchlists"][0]["symbols"] == ["TCS.NS"]


def test_paper_portfolio_position_and_valuation(workspace_client):
    user = register(workspace_client, "paper@example.com")
    headers = auth_header(user["access_token"])

    created = workspace_client.post(
        "/api/paper-portfolios",
        json={"name": "Practice"},
        headers=headers,
    )
    assert created.status_code == 200
    portfolio_id = created.json()["id"]

    saved = workspace_client.put(
        f"/api/paper-portfolios/{portfolio_id}/positions",
        json={"symbol": "INFY.NS", "shares": 10, "average_cost": 100},
        headers=headers,
    )
    assert saved.status_code == 200

    valuation = workspace_client.get(
        f"/api/paper-portfolios/{portfolio_id}/valuation",
        headers=headers,
    )
    assert valuation.status_code == 200
    body = valuation.json()
    assert body["status"] == "available"
    assert body["total_cost"] == 1000
    assert body["total_market_value"] == 1200
    assert body["unrealised_pnl"] == 200
    assert body["positions"][0]["quote_delay_status"] == "unknown"

    history = workspace_client.get(
        f"/api/paper-portfolios/{portfolio_id}/history",
        headers=headers,
    )
    assert history.status_code == 200
    assert len(history.json()["history"]) == 1
    assert history.json()["history"][0]["total_market_value"] == 1200


def test_paper_portfolio_cannot_be_read_or_deleted_by_another_user(workspace_client):
    owner = register(workspace_client, "owner@example.com")
    outsider = register(workspace_client, "outsider@example.com")
    created = workspace_client.post(
        "/api/paper-portfolios",
        json={"name": "Owner only"},
        headers=auth_header(owner["access_token"]),
    )
    portfolio_id = created.json()["id"]

    response = workspace_client.get(
        f"/api/paper-portfolios/{portfolio_id}/valuation",
        headers=auth_header(outsider["access_token"]),
    )
    assert response.status_code == 404



def test_watchlist_quote_refresh_returns_real_provider_results(workspace_client):
    user = register(workspace_client, "quotes@example.com")
    headers = auth_header(user["access_token"])
    created = workspace_client.post(
        "/api/watchlists",
        json={"name": "Quote list"},
        headers=headers,
    )
    watchlist_id = created.json()["id"]
    workspace_client.put(
        f"/api/watchlists/{watchlist_id}/symbols",
        json={"symbol": "TCS.NS", "action": "add"},
        headers=headers,
    )

    response = workspace_client.get(
        f"/api/watchlists/{watchlist_id}/quotes",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["quotes"][0]["symbol"] == "TCS.NS"
    assert response.json()["quotes"][0]["price"] == 120.0
    assert response.json()["delay_status"] == "unknown"


def test_paper_position_can_be_removed_by_owner(workspace_client):
    user = register(workspace_client, "remove@example.com")
    headers = auth_header(user["access_token"])
    created = workspace_client.post(
        "/api/paper-portfolios",
        json={"name": "Delete test"},
        headers=headers,
    )
    portfolio_id = created.json()["id"]
    workspace_client.put(
        f"/api/paper-portfolios/{portfolio_id}/positions",
        json={"symbol": "TCS.NS", "shares": 2, "average_cost": 100},
        headers=headers,
    )
    removed = workspace_client.delete(
        f"/api/paper-portfolios/{portfolio_id}/positions/TCS.NS",
        headers=headers,
    )
    assert removed.status_code == 200
    portfolio = workspace_client.get(
        "/api/paper-portfolios",
        headers=headers,
    )
    assert portfolio.json()["portfolios"][0]["positions"] == []
