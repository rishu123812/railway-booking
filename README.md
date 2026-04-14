# Railway Reservation System

A web-based railway ticket booking system built with **FastAPI**, **SQLite**, and **Jinja2** templates.

## Features

- **User Registration & Login** -- Create an account with secure bcrypt password hashing, session-based authentication via signed cookies.
- **Train Schedule** -- Browse 6 pre-seeded Indian railway routes with real-time seat availability.
- **Ticket Booking** -- Select a train, travel class (Sleeper / AC 3-Tier / AC 2-Tier / AC 1st Class), date, and passenger details. Automatic seat allocation and fare calculation.
- **My Tickets** -- View all bookings with stats dashboard (total bookings, confirmed, cancelled, total spent).
- **Ticket Cancellation** -- Search by ticket ID and cancel with confirmation. Seats are restored upon cancellation.

## Tech Stack

| Layer     | Technology              |
|-----------|-------------------------|
| Backend   | Python, FastAPI         |
| Database  | SQLite + SQLAlchemy ORM |
| Templates | Jinja2                  |
| Auth      | bcrypt + itsdangerous   |
| Testing   | pytest + httpx          |

## Project Structure

```
.
├── main.py            # FastAPI app -- all routes and handlers
├── database.py        # SQLAlchemy engine, session, and DB init
├── models.py          # User, Train, Booking models + seed data
├── requirements.txt   # Python dependencies
├── test_app.py        # 37 tests covering every route handler
├── templates/
│   ├── base.html      # Base layout (nav, fonts, head)
│   ├── auth.html      # Login / Register page
│   ├── trains.html    # Train schedule listing
│   ├── book.html      # Booking form
│   ├── tickets.html   # My Tickets + stats dashboard
│   └── cancel.html    # Cancel ticket search & confirm
└── static/
    └── style.css      # All styles
```

## Prerequisites

- Python 3.9 or higher

## Setup & Run

1. **Clone the repository**

   ```bash
   git clone https://github.com/rishu123812/railway-booking.git
   cd railway-booking
   ```

2. **Create a virtual environment**

   ```bash
   python3 -m venv venv
   source venv/bin/activate        # macOS / Linux
   venv\Scripts\activate           # Windows
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the server**

   ```bash
   python3 main.py
   ```

   The app starts at **http://127.0.0.1:8000**

5. **Open in browser**

   Go to `http://127.0.0.1:8000` -- you'll see the login page. Register a new account to get started.

## Running Tests

```bash
source venv/bin/activate
pip install pytest httpx          # if not already installed
python3 -m pytest test_app.py -v
```

All 37 tests cover:

- Home redirects (authenticated / unauthenticated)
- Registration (success, duplicate username, redirect when logged in)
- Login (success, wrong password, nonexistent user, redirect when logged in)
- Logout
- Train listing (auth guard, all 6 trains displayed)
- Booking (success, invalid train, fare calculation by class, auth guard)
- Tickets (empty state, booked ticket display, stats, success message)
- Cancellation (search, cancel, already cancelled, not found, auth guard)
- Seat availability (decreases after booking, restores after cancellation)

## Notes

- The SQLite database (`railway.db`) is auto-created on first run with 6 seed trains.
- Delete `railway.db` to reset all data and start fresh.
- The secret key in `main.py` should be changed for any production use.
