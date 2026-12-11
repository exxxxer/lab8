import json
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app, raise_server_exceptions=False)
user = {"username": "alice", "age": 25, "email": "alice@example.com", "password": "Secure9!"}


@pytest.mark.parametrize("path,status,kind", [
    ("/test/a/-5", 409, "CustomAError"), ("/test/b/200", 404, "CustomBError"),
    ("/test/boom", 500, "InternalServerError"), ("/missing", 404, "HTTPException")
])
def test_errors_and_log(path, status, kind):
    response = client.get(path)
    assert response.status_code == status
    assert response.json()["error_type"] == kind
    request_id = response.headers["X-Request-ID"]
    UUID(request_id)
    records = (json.loads(line)["record"]["extra"] for line in
               Path(settings.log_file).read_text(encoding="utf-8").splitlines())
    assert any(r["request_id"] == request_id and r["status_code"] == status for r in records)


def test_unique_ids():
    assert client.get("/").headers["X-Request-ID"] != client.get("/").headers["X-Request-ID"]


def test_registration():
    response = client.post("/users/register", json=user)
    assert response.status_code == 200
    assert response.json() == {"username": "alice", "email": user["email"]}


def test_invalid_fields_and_masking():
    invalid = {"username": "a", "age": 18, "email": "bad", "password": "weakSecret"}
    response = client.post("/users/register", json=invalid, headers={"X-API-Key": "private-key-123"})
    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert {e["field"] for e in response.json()["errors"]} == {"body." + k for k in invalid}
    logs = Path(settings.log_file).read_text(encoding="utf-8")
    assert "private-key-123" not in logs and "weakSecret" not in logs


@pytest.mark.parametrize("password", ["NoDigits!", "NoSpecial9", "x1!", "a" * 17 + "1!"])
def test_password(password):
    response = client.post("/users/register", json={**user, "password": password})
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "body.password"


def test_openapi():
    doc = client.get("/openapi.json").json()
    media = doc["paths"]["/users/register"]["post"]["responses"]["422"]["content"]
    assert media["application/problem+json"]["example"]["status"] == 422
