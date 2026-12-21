"""Unit tests for the Event Management API.

Run with: pytest test.py -v
"""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

load_dotenv()
if os.environ["TEST_DATABASE_URL"] == os.environ["SQLALCHEMY_DATABASE_URL"]:
    pytest.exit("TEST_DATABASE_URL must be a separate database, its tables get deleted")
# Must be set before importing the app, so the app connects to the test database
os.environ["SQLALCHEMY_DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]

from db import Base, create_table, engine  # noqa: E402
from main import app  # noqa: E402

EVENT = {
    "title": "Python Workshop",
    "description": "Intro to FastAPI",
    "event_date": "2026-11-20",
    "location": "Lahore",
    "capacity": 2,
}
ACCOUNT = {"email": "admin@example.com", "password": "password123"}


async def reset_tables():
    """Delete and recreate all tables so every test starts empty."""
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await create_table()


@pytest.fixture
def client():
    """Client that is not logged in."""
    with TestClient(app) as test_client:
        test_client.portal.call(reset_tables)
        yield test_client


@pytest.fixture
def user(client):
    """Client that is logged in."""
    client.post("/auth/signup", json=ACCOUNT)
    form = {"username": ACCOUNT["email"], "password": ACCOUNT["password"]}
    token = client.post("/auth/login", data=form).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
def event_id(user):
    """Id of a saved event with 2 places."""
    return user.post("/events", json=EVENT).json()["id"]


def register(client, event_id, name):
    """Register an employee whose email is made from the name."""
    body = {"employee_name": name, "employee_email": f"{name}@example.com"}
    return client.post(f"/events/{event_id}/registrations", json=body)


# ---------- Events ----------

def test_create_and_get_event(user):
    """A created event can be read back."""
    response = user.post("/events", json=EVENT)
    assert response.status_code == 201
    event = response.json()
    assert event == EVENT | {"id": event["id"]}
    assert user.get(f"/events/{event['id']}").json() == event
    assert user.get("/events").json() == [event]


@pytest.mark.parametrize(
    "change",
    [{"title": ""}, {"title": "  "}, {"event_date": "2026-13-45"}, {"capacity": 0}, {"location": None}],
)
def test_invalid_event(user, change):
    """Invalid event data returns 422 and is not saved."""
    assert user.post("/events", json=EVENT | change).status_code == 422
    assert user.get("/events").json() == []


def test_update_event(user, event_id):
    """PUT saves the new values."""
    response = user.put(f"/events/{event_id}", json=EVENT | {"title": "New title"})
    assert response.status_code == 200
    assert user.get(f"/events/{event_id}").json()["title"] == "New title"


def test_delete_event(user, event_id):
    """An event is deleted together with its registrations."""
    register(user, event_id, "sara")
    assert user.delete(f"/events/{event_id}").status_code == 204
    assert user.get(f"/events/{event_id}").status_code == 404


def test_event_not_found(user):
    """An unknown event returns 404 everywhere."""
    assert user.get("/events/999").status_code == 404
    assert user.put("/events/999", json=EVENT).status_code == 404
    assert user.delete("/events/999").status_code == 404
    assert user.get("/events/999/registrations").status_code == 404
    assert register(user, 999, "sara").status_code == 404


def test_pagination_and_filters(user):
    """skip, limit, title and date return the right events."""
    for number in range(12):
        user.post("/events", json=EVENT | {"title": f"Meeting {number}"})
    user.post("/events", json=EVENT | {"event_date": "2026-12-01"})

    assert len(user.get("/events").json()) == 10
    page = user.get("/events?skip=2&limit=3").json()
    assert [event["title"] for event in page] == ["Meeting 2", "Meeting 3", "Meeting 4"]
    assert [event["title"] for event in user.get("/events?title=python").json()] == ["Python Workshop"]
    assert [event["title"] for event in user.get("/events?date=2026-12-01").json()] == ["Python Workshop"]
    assert user.get("/events?limit=0").status_code == 422
    assert user.get("/events?date=wrong").status_code == 422


# ---------- Registrations ----------

def test_register_list_and_cancel(user, event_id):
    """An employee can register, appears in the list and can cancel."""
    response = register(user, event_id, "sara")
    assert response.status_code == 201
    url = f"/events/{event_id}/registrations"
    assert user.get(url).json() == [response.json()]

    registration_url = f"/registrations/{response.json()['id']}"
    assert user.delete(registration_url).status_code == 204
    assert user.get(url).json() == []
    assert user.delete(registration_url).status_code == 404


def test_duplicate_registration(user, event_id):
    """The same email cannot register twice, even in capital letters."""
    register(user, event_id, "sara")
    assert register(user, event_id, "SARA").status_code == 409


def test_event_capacity(user, event_id):
    """A full event refuses new employees and its capacity cannot go below 2."""
    register(user, event_id, "sara")
    register(user, event_id, "ali")
    assert register(user, event_id, "omar").status_code == 409
    assert user.put(f"/events/{event_id}", json=EVENT | {"capacity": 1}).status_code == 409


def test_capacity_with_simultaneous_requests(user, event_id):
    """8 requests at the same time for 2 places give exactly 2 registrations."""
    with ThreadPoolExecutor(8) as pool:
        responses = pool.map(lambda number: register(user, event_id, f"user{number}"), range(8))
        codes = sorted(response.status_code for response in responses)
    assert codes == [201] * 2 + [409] * 6


def test_invalid_registration(user, event_id):
    """Missing or wrong employee data returns 422."""
    url = f"/events/{event_id}/registrations"
    assert user.post(url, json={}).status_code == 422
    body = {"employee_name": "Sara", "employee_email": "wrong"}
    assert user.post(url, json=body).status_code == 422


# ---------- Authentication ----------

def test_login_required(client):
    """Without a token, viewing events works but protected endpoints return 401."""
    assert client.get("/events").status_code == 200
    assert client.post("/events", json=EVENT).status_code == 401
    assert client.put("/events/1", json=EVENT).status_code == 401
    assert client.delete("/events/1").status_code == 401
    assert register(client, 1, "sara").status_code == 401
    assert client.get("/events/1/registrations").status_code == 401
    assert client.delete("/registrations/1").status_code == 401
    wrong_token = {"Authorization": "Bearer wrong"}
    assert client.post("/events", json=EVENT, headers=wrong_token).status_code == 401


def test_signup_and_login_errors(client):
    """A used email returns 409, a wrong password 401."""
    response = client.post("/auth/signup", json=ACCOUNT)
    assert response.status_code == 201
    assert "password" not in response.text
    assert client.post("/auth/signup", json=ACCOUNT).status_code == 409
    form = {"username": ACCOUNT["email"], "password": "wrong"}
    assert client.post("/auth/login", data=form).status_code == 401
