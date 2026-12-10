"""Tests for FastAPI endpoints (/api/travel, /api/config, /health)."""

from unittest.mock import patch

from src.config.session import MissingCredentialsError


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["storage_mode"] in ("memory", "postgres")
    assert "ready" in data
    assert "cache" in data


def test_get_config_hides_secrets(client):
    resp = client.get("/api/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "ready" in data
    assert data["storage_mode"] in ("memory", "postgres")
    assert "credentials" in data
    assert "GROQ_API_KEY" in data["credentials"]
    assert "DATABASE_URL" in data["credentials"]


def test_health_and_config_reflect_memory_vs_postgres_mode(client):
    with patch("app.check_groq_api_key", return_value=(True, "OK")):
        r_mem = client.post("/api/config", json={"groq_api_key": "gsk_only"})
    assert r_mem.status_code == 200
    assert r_mem.json()["ready"] is True
    assert r_mem.json()["storage_mode"] == "memory"

    h_mem = client.get("/health")
    assert h_mem.status_code == 200
    assert h_mem.json()["ready"] is True
    assert h_mem.json()["storage_mode"] == "memory"

    with patch("app.check_database_url", return_value=(True, "OK")):
        r_pg = client.post(
            "/api/config",
            json={"database_url": "postgresql://user:pass@localhost:5432/db"},
        )
    assert r_pg.status_code == 200
    assert r_pg.json()["storage_mode"] == "postgres"

    h_pg = client.get("/health")
    assert h_pg.status_code == 200
    assert h_pg.json()["storage_mode"] == "postgres"

    client.delete("/api/config")


def test_post_config_valid_and_delete(client):
    with patch("app.check_groq_api_key", return_value=(True, "OK")), \
         patch("app.check_database_url", return_value=(True, "OK")):
        resp = client.post(
            "/api/config",
            json={
                "groq_api_key": "gsk_fake_test_key",
                "database_url": "postgresql://user:pass@localhost:5432/db",
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["ready"] is True
    assert data["credentials"]["GROQ_API_KEY"]["source"] == "session"

    del_resp = client.delete("/api/config")
    assert del_resp.status_code == 200
    assert del_resp.json()["success"] is True


def test_post_config_invalid_returns_400(client):
    with patch("app.check_groq_api_key", return_value=(False, "401 Unauthorized")), \
         patch("app.check_database_url", return_value=(False, "Connection refused")):
        resp = client.post(
            "/api/config",
            json={"groq_api_key": "bad", "database_url": "bad_url"},
        )
    assert resp.status_code == 400
    data = resp.json()
    assert data["success"] is False
    assert "groq_api_key" in data["errors"]
    assert "database_url" in data["errors"]


def test_travel_empty_message_returns_400(client):
    resp = client.post("/api/travel", json={"message": "   "})
    assert resp.status_code == 400
    assert resp.json()["success"] is False


def test_travel_missing_credentials_returns_428(client):
    with patch(
        "app.run_travel_agent",
        side_effect=MissingCredentialsError(["GROQ_API_KEY", "DATABASE_URL"]),
    ):
        resp = client.post(
            "/api/travel",
            json={"message": "Mumbai to Goa, 3 days"},
        )
    assert resp.status_code == 428
    data = resp.json()
    assert data["success"] is False
    assert data["missing"] == ["GROQ_API_KEY", "DATABASE_URL"]


def test_travel_success_with_mocked_runner(client):
    fake_result = {
        "thread_id": "user_abc123",
        "answer": "Here is your Goa trip plan.",
        "flight_results": "BOM -> GOI",
        "hotel_results": "Hotel Taj Goa",
        "weather_results": "30C sunny",
        "hidden_gems": "Chorao Island (from search)",
        "history_stories": "Amber Fort (documented)",
        "local_guide": "Culture & etiquette (from search)",
        "itinerary": "Day 1: Beach",
        "llm_calls": 8,
    }
    with patch("app.run_travel_agent", return_value=fake_result):
        resp = client.post(
            "/api/travel",
            json={"message": "Mumbai to Goa, 3 days, budget 30000 INR"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["thread_id"] == "user_abc123"
    assert data["answer"] == "Here is your Goa trip plan."
    assert data["hidden_gems"] == "Chorao Island (from search)"
    assert data["history_stories"] == "Amber Fort (documented)"
    assert data["local_guide"] == "Culture & etiquette (from search)"
    assert data["llm_calls"] == 8


def test_travel_internal_error_returns_500(client):
    with patch("app.run_travel_agent", side_effect=RuntimeError("boom")):
        resp = client.post("/api/travel", json={"message": "Paris in July"})
    assert resp.status_code == 500
    assert resp.json()["error"] == "boom"
