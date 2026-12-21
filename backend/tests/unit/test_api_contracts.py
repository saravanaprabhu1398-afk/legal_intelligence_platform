"""REST contract behaviour that holds before any feature is built."""

from fastapi.testclient import TestClient


def test_healthz(client: TestClient) -> None:
    assert client.get("/healthz").json() == {"status": "ok"}


def test_unbuilt_capability_returns_501_with_stable_error_body(client: TestClient) -> None:
    r = client.post("/v1/legal/questions", json={"question": "What is the notice period?"})
    assert r.status_code == 501
    assert r.json()["error"]["code"] == "not_implemented"


def test_tenant_cannot_be_chosen_in_request_body(client: TestClient) -> None:
    """Rule 2: the tenant comes from credentials only. Unknown fields are rejected, not ignored."""
    r = client.post(
        "/v1/legal/questions",
        json={"question": "What is the notice period?", "tenant_id": "someone-else"},
    )
    assert r.status_code == 422


def test_tenant_cannot_be_chosen_in_query_string(client: TestClient) -> None:
    r = client.get("/v1/legal/search", params={"q": "wages", "tenant_id": "someone-else"})
    assert r.status_code == 422


def test_jurisdiction_must_be_iso_3166_2(client: TestClient) -> None:
    ok = client.get("/v1/legal/search", params={"q": "wages", "jurisdiction": ["IN", "IN-TN"]})
    assert ok.status_code == 501  # valid input reaches the (unbuilt) service
    bad = client.get("/v1/legal/search", params={"q": "wages", "jurisdiction": "Tamil Nadu"})
    assert bad.status_code == 422
