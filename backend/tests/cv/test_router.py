from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from app.cv.extract import MAX_FILE_BYTES

CV = """Olena Pryklad
olena@mail.example.com, +380 50 123 45 67
Acme, 2020 – 2023: built order processing in Python and Postgres"""
REDACTED_CV = """[NAME]
[EMAIL], [PHONE]
Acme, 2020 – 2023: built order processing in Python and Postgres"""
NAMES = ["Olena Pryklad", "Олена Приклад"]


def preview(client: TestClient, data: bytes, names: list[str]) -> Response:
    return client.post("/api/cvs/preview", files={"file": ("cv.txt", data)}, data={"names": names})


def save(client: TestClient, text: str = CV) -> dict[str, Any]:
    response = client.post("/api/cvs", json={"text": text, "names": NAMES})
    assert response.status_code == 201
    body: dict[str, Any] = response.json()
    return body


def test_preview_returns_redacted_text(client: TestClient) -> None:
    response = preview(client, CV.encode(), NAMES)

    assert response.status_code == 200
    assert response.json() == {
        "text": REDACTED_CV,
        "removed": {"name": 1, "email": 1, "phone": 1},
    }


@pytest.mark.parametrize(
    ("data", "names", "message"),
    [
        pytest.param(b"\x89PNG\x00", NAMES, "not supported", id="wrong-type"),
        pytest.param(b"a" * (MAX_FILE_BYTES + 1), NAMES, "larger than 5 MB", id="too-large"),
        pytest.param(CV.encode(), [" . "], "Enter your name", id="no-real-name"),
    ],
)
def test_preview_explains_what_is_wrong(
    client: TestClient, data: bytes, names: list[str], message: str
) -> None:
    response = preview(client, data, names)

    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_preview_requires_names(client: TestClient) -> None:
    assert preview(client, CV.encode(), []).status_code == 422


def test_saved_text_is_redacted_again(db_client: TestClient) -> None:
    saved = save(db_client)

    assert saved["redacted_text"] == REDACTED_CV
    assert db_client.get(f"/api/cvs/{saved['id']}").json() == saved


def test_save_drops_null_characters_that_postgres_rejects(db_client: TestClient) -> None:
    assert save(db_client, CV + "\x00")["redacted_text"] == REDACTED_CV


@pytest.mark.parametrize("body", [{"text": "short", "names": NAMES}, {"text": CV, "names": ["A"]}])
def test_save_rejects_unusable_input(db_client: TestClient, body: dict[str, Any]) -> None:
    assert db_client.post("/api/cvs", json=body).status_code == 400
    assert db_client.get("/api/cvs").json() == []


def test_list_shows_newest_first_without_text(db_client: TestClient) -> None:
    first, second = save(db_client), save(db_client)

    cvs = db_client.get("/api/cvs").json()

    assert [cv["id"] for cv in cvs] == [second["id"], first["id"]]
    assert set(cvs[0]) == {"id", "created_at"}


def test_delete_removes_only_that_cv(db_client: TestClient) -> None:
    kept, deleted = save(db_client), save(db_client)

    assert db_client.delete(f"/api/cvs/{deleted['id']}").status_code == 204
    assert db_client.get(f"/api/cvs/{deleted['id']}").status_code == 404
    assert [cv["id"] for cv in db_client.get("/api/cvs").json()] == [kept["id"]]


def test_unknown_cv_is_not_found(db_client: TestClient) -> None:
    assert db_client.get(f"/api/cvs/{uuid4()}").status_code == 404
    assert db_client.delete(f"/api/cvs/{uuid4()}").status_code == 404
