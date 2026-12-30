from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.jobs.router import MAX_JOB_CHARS

JOB = """  Backend Developer
We are a small company that builds tools for logistics and delivery services.

Requirements
- Python та PostgreSQL"""


def save(client: TestClient, **body: str) -> dict[str, Any]:
    response = client.post("/api/jobs", json={"text": JOB} | body)
    assert response.status_code == 201
    saved: dict[str, Any] = response.json()
    return saved


def test_job_is_stored_with_sections(db_client: TestClient) -> None:
    saved = save(db_client)

    assert saved["title"] == "Backend Developer"
    assert saved["text"] == JOB.strip()
    assert [section["kind"] for section in saved["sections"]] == ["other", "requirements"]
    assert saved["sections"][1]["text"] == "- Python та PostgreSQL"
    assert db_client.get(f"/api/jobs/{saved['id']}").json() == saved


def test_title_can_be_given(db_client: TestClient) -> None:
    assert save(db_client, title="  Dev at\nAcme ")["title"] == "Dev at Acme"


def test_long_first_line_is_cut_for_the_title(db_client: TestClient) -> None:
    assert save(db_client, text="a" * 500)["title"] == "a" * 200


@pytest.mark.parametrize(
    ("text", "message"),
    [(" \n ", "too short"), ("a" * (MAX_JOB_CHARS + 1), "longer than 30,000")],
)
def test_rejects_unusable_text(client: TestClient, text: str, message: str) -> None:
    response = client.post("/api/jobs", json={"text": text})

    assert response.status_code == 400
    assert message in response.json()["detail"]


def test_list_and_delete(db_client: TestClient) -> None:
    first, second = save(db_client, title="First"), save(db_client, title="Second")
    assert [job["title"] for job in db_client.get("/api/jobs").json()] == ["Second", "First"]

    assert db_client.delete(f"/api/jobs/{second['id']}").status_code == 204

    assert [job["id"] for job in db_client.get("/api/jobs").json()] == [first["id"]]
    assert "text" not in db_client.get("/api/jobs").json()[0]


def test_unknown_job_is_not_found(db_client: TestClient) -> None:
    assert db_client.get(f"/api/jobs/{uuid4()}").status_code == 404
    assert db_client.delete(f"/api/jobs/{uuid4()}").status_code == 404
