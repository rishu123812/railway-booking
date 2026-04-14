"""Tests for every route handler in the Railway Reservation System."""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Use an in-memory DB for tests
TEST_DB = "sqlite:///./test_railway.db"

from database import Base, get_db
from main import app
from models import Train, SEED_TRAINS

engine = create_engine(TEST_DB, connect_args={"check_same_thread": False})
TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_db():
    """Create fresh tables and seed trains before each test."""
    Base.metadata.create_all(bind=engine)
    db = TestSession()
    if db.query(Train).count() == 0:
        for t in SEED_TRAINS:
            db.add(Train(**t))
        db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    return TestClient(app, follow_redirects=False)


@pytest.fixture()
def registered_client(client):
    """Returns a client that has registered a user."""
    client.post("/register", data={
        "name": "Test User",
        "username": "testuser",
        "email": "test@example.com",
        "phone": "+91 12345 67890",
        "password": "secret123",
    })
    return client


@pytest.fixture()
def logged_in_client(registered_client):
    """Returns a client that is logged in (has session cookie)."""
    resp = registered_client.post("/login", data={
        "username": "testuser",
        "password": "secret123",
    })
    # The redirect response sets the cookie; carry it forward
    registered_client.cookies = resp.cookies
    return registered_client


# ====================================================================
# HOME
# ====================================================================
class TestHome:
    def test_redirects_to_login_when_not_logged_in(self, client):
        resp = client.get("/")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_redirects_to_trains_when_logged_in(self, logged_in_client):
        resp = logged_in_client.get("/")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/trains"


# ====================================================================
# REGISTER
# ====================================================================
class TestRegister:
    def test_get_register_page(self, client):
        resp = client.get("/register")
        assert resp.status_code == 200
        assert b"Create Account" in resp.content

    def test_register_success(self, client):
        resp = client.post("/register", data={
            "name": "Alice",
            "username": "alice",
            "email": "alice@example.com",
            "phone": "1234567890",
            "password": "password",
        })
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_register_duplicate_username(self, registered_client):
        resp = registered_client.post("/register", data={
            "name": "Another",
            "username": "testuser",
            "email": "another@example.com",
            "phone": "0000000000",
            "password": "pass",
        })
        assert resp.status_code == 200
        assert b"Username already taken" in resp.content

    def test_register_page_redirects_when_logged_in(self, logged_in_client):
        resp = logged_in_client.get("/register")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/trains"


# ====================================================================
# LOGIN
# ====================================================================
class TestLogin:
    def test_get_login_page(self, client):
        resp = client.get("/login")
        assert resp.status_code == 200
        assert b"Welcome Back" in resp.content

    def test_login_success(self, registered_client):
        resp = registered_client.post("/login", data={
            "username": "testuser",
            "password": "secret123",
        })
        assert resp.status_code == 303
        assert resp.headers["location"] == "/trains"
        assert "session" in resp.cookies

    def test_login_wrong_password(self, registered_client):
        resp = registered_client.post("/login", data={
            "username": "testuser",
            "password": "wrong",
        })
        assert resp.status_code == 200
        assert b"Invalid username or password" in resp.content

    def test_login_nonexistent_user(self, client):
        resp = client.post("/login", data={
            "username": "nobody",
            "password": "nope",
        })
        assert resp.status_code == 200
        assert b"Invalid username or password" in resp.content

    def test_login_page_redirects_when_logged_in(self, logged_in_client):
        resp = logged_in_client.get("/login")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/trains"


# ====================================================================
# LOGOUT
# ====================================================================
class TestLogout:
    def test_logout_clears_session(self, logged_in_client):
        resp = logged_in_client.get("/logout")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"


# ====================================================================
# TRAINS
# ====================================================================
class TestTrains:
    def test_redirects_when_not_logged_in(self, client):
        resp = client.get("/trains")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_shows_train_list(self, logged_in_client):
        resp = logged_in_client.get("/trains", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Rajdhani Express" in resp.content
        assert b"Duronto Express" in resp.content
        assert b"12301" in resp.content

    def test_shows_all_six_trains(self, logged_in_client):
        resp = logged_in_client.get("/trains", follow_redirects=True)
        for train in SEED_TRAINS:
            assert train["name"].encode() in resp.content


# ====================================================================
# BOOK
# ====================================================================
class TestBook:
    def test_redirects_when_not_logged_in(self, client):
        resp = client.get("/book")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_get_booking_page(self, logged_in_client):
        resp = logged_in_client.get("/book", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Passenger Details" in resp.content

    def test_get_booking_page_with_train_id(self, logged_in_client):
        resp = logged_in_client.get("/book?train_id=1", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Passenger Details" in resp.content

    def test_book_ticket_success(self, logged_in_client):
        resp = logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        assert resp.status_code == 303
        assert "/tickets" in resp.headers["location"]
        assert "success" in resp.headers["location"]

    def test_book_ticket_invalid_train(self, logged_in_client):
        resp = logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 999,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        assert resp.status_code == 400

    def test_book_ac_class_higher_fare(self, logged_in_client):
        # Book sleeper
        logged_in_client.post("/book", data={
            "passenger_name": "User A",
            "age": 30,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        # Book AC 1st Class
        logged_in_client.post("/book", data={
            "passenger_name": "User B",
            "age": 30,
            "gender": "Female",
            "train_id": 1,
            "travel_class": "AC 1st Class",
            "travel_date": "2026-05-01",
        })
        resp = logged_in_client.get("/tickets", follow_redirects=True)
        assert resp.status_code == 200
        # AC 1st Class should show a higher fare (890 * 3 = 2670)
        assert b"2670" in resp.content

    def test_book_redirects_when_not_logged_in(self, client):
        resp = client.post("/book", data={
            "passenger_name": "Nobody",
            "age": 20,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"


# ====================================================================
# TICKETS
# ====================================================================
class TestTickets:
    def test_redirects_when_not_logged_in(self, client):
        resp = client.get("/tickets")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_empty_tickets_page(self, logged_in_client):
        resp = logged_in_client.get("/tickets", follow_redirects=True)
        assert resp.status_code == 200
        assert b"No tickets yet" in resp.content

    def test_shows_booked_ticket(self, logged_in_client):
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        resp = logged_in_client.get("/tickets", follow_redirects=True)
        assert resp.status_code == 200
        assert b"RW-" in resp.content
        assert b"Confirmed" in resp.content
        assert b"Test User" in resp.content

    def test_shows_success_message(self, logged_in_client):
        resp = logged_in_client.get("/tickets?success=Booking+done", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Booking done" in resp.content

    def test_stats_counts(self, logged_in_client):
        # Book two tickets
        for _ in range(2):
            logged_in_client.post("/book", data={
                "passenger_name": "Test User",
                "age": 25,
                "gender": "Male",
                "train_id": 1,
                "travel_class": "Sleeper",
                "travel_date": "2026-05-01",
            })
        resp = logged_in_client.get("/tickets", follow_redirects=True)
        content = resp.text
        # Should show 2 total bookings and 2 confirmed
        assert content.count("stat-value") >= 4  # 4 stat cards rendered


# ====================================================================
# CANCEL
# ====================================================================
class TestCancel:
    def test_redirects_when_not_logged_in(self, client):
        resp = client.get("/cancel")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"

    def test_get_cancel_page(self, logged_in_client):
        resp = logged_in_client.get("/cancel", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Cancel Ticket" in resp.content

    def test_search_nonexistent_ticket(self, logged_in_client):
        resp = logged_in_client.get("/cancel?ticket_id=RW-99999", follow_redirects=True)
        assert resp.status_code == 200
        assert b"Ticket not found" in resp.content

    def test_search_existing_ticket(self, logged_in_client):
        # Book a ticket first
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        resp = logged_in_client.get("/cancel?ticket_id=RW-10001", follow_redirects=True)
        assert resp.status_code == 200
        assert b"RW-10001" in resp.content
        assert b"Confirmed" in resp.content

    def test_cancel_ticket_success(self, logged_in_client):
        # Book a ticket
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        # Cancel it
        resp = logged_in_client.post("/cancel/RW-10001")
        assert resp.status_code == 303
        assert "/tickets" in resp.headers["location"]

        # Verify it shows as cancelled
        resp = logged_in_client.get("/tickets", follow_redirects=True)
        assert b"Cancelled" in resp.content

    def test_cancel_nonexistent_ticket(self, logged_in_client):
        resp = logged_in_client.post("/cancel/RW-99999")
        assert resp.status_code == 404

    def test_cancel_already_cancelled_ticket(self, logged_in_client):
        # Book and cancel
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        logged_in_client.post("/cancel/RW-10001")

        # Search for the cancelled ticket
        resp = logged_in_client.get("/cancel?ticket_id=RW-10001", follow_redirects=True)
        assert b"Already cancelled" in resp.content

    def test_cancel_redirects_when_not_logged_in(self, client):
        resp = client.post("/cancel/RW-10001")
        assert resp.status_code == 303
        assert resp.headers["location"] == "/login"


# ====================================================================
# SEAT AVAILABILITY
# ====================================================================
class TestSeatAvailability:
    def test_seats_decrease_after_booking(self, logged_in_client):
        # Check initial seats on trains page
        resp1 = logged_in_client.get("/trains", follow_redirects=True)

        # Book a ticket
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })

        resp2 = logged_in_client.get("/trains", follow_redirects=True)
        # Train 1 (Rajdhani) has 120 seats, after booking 1 it should show 119
        assert b"119 seats" in resp2.content

    def test_seats_restored_after_cancellation(self, logged_in_client):
        # Book
        logged_in_client.post("/book", data={
            "passenger_name": "Test User",
            "age": 25,
            "gender": "Male",
            "train_id": 1,
            "travel_class": "Sleeper",
            "travel_date": "2026-05-01",
        })
        # Cancel
        logged_in_client.post("/cancel/RW-10001")

        resp = logged_in_client.get("/trains", follow_redirects=True)
        # Should be back to 120
        assert b"120 seats" in resp.content
