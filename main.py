import math
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import bcrypt
from itsdangerous import URLSafeSerializer

from database import get_db, init_db, SessionLocal
from models import User, Train, Booking, CLASS_MULTIPLIER, SEED_TRAINS

SECRET_KEY = "railway-secret-key-change-in-production"
signer = URLSafeSerializer(SECRET_KEY)


# ---------------------------------------------------------------------------
# Lifespan — seed DB on startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    if db.query(Train).count() == 0:
        for t in SEED_TRAINS:
            db.add(Train(**t))
        db.commit()
    db.close()
    yield


app = FastAPI(title="RailWay — Reservation System", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def get_current_user(request: Request, db: Session):
    token = request.cookies.get("session")
    if not token:
        return None
    try:
        user_id = signer.loads(token)
        return db.query(User).filter(User.id == user_id).first()
    except Exception:
        return None


def require_login(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse("/trains", status_code=303)
    return RedirectResponse("/login", status_code=303)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse("/trains", status_code=303)
    return templates.TemplateResponse("auth.html", {
        "request": request, "tab": "login", "error": None,
    })


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user:
        return RedirectResponse("/trains", status_code=303)
    return templates.TemplateResponse("auth.html", {
        "request": request, "tab": "register", "error": None,
    })


@app.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == username).first()
    if not user or not bcrypt.checkpw(password.encode(), user.password_hash.encode()):
        return templates.TemplateResponse("auth.html", {
            "request": request, "tab": "login",
            "error": "Invalid username or password",
        })
    response = RedirectResponse("/trains", status_code=303)
    response.set_cookie("session", signer.dumps(user.id), httponly=True, max_age=86400)
    return response


@app.post("/register")
def register_submit(
    request: Request,
    name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.username == username).first():
        return templates.TemplateResponse("auth.html", {
            "request": request, "tab": "register",
            "error": "Username already taken",
        })
    user = User(
        username=username,
        name=name,
        email=email,
        phone=phone,
        password_hash=bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
    )
    db.add(user)
    db.commit()
    response = RedirectResponse("/login", status_code=303)
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("session")
    return response


# ---------------------------------------------------------------------------
# Trains
# ---------------------------------------------------------------------------
@app.get("/trains", response_class=HTMLResponse)
def trains_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)
    trains = db.query(Train).all()
    return templates.TemplateResponse("trains.html", {
        "request": request, "user": user, "trains": trains, "active": "trains",
    })


# ---------------------------------------------------------------------------
# Book
# ---------------------------------------------------------------------------
@app.get("/book", response_class=HTMLResponse)
def book_page(
    request: Request,
    train_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)
    trains = db.query(Train).all()
    return templates.TemplateResponse("book.html", {
        "request": request, "user": user, "trains": trains,
        "selected_train_id": train_id, "active": "book",
        "classes": list(CLASS_MULTIPLIER.keys()), "error": None,
    })


@app.post("/book")
def book_submit(
    request: Request,
    passenger_name: str = Form(...),
    age: int = Form(...),
    gender: str = Form(...),
    train_id: int = Form(...),
    travel_class: str = Form(...),
    travel_date: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    train = db.query(Train).filter(Train.id == train_id).first()
    if not train:
        raise HTTPException(400, "Train not found")

    if train.available_seats <= 0:
        trains = db.query(Train).all()
        return templates.TemplateResponse("book.html", {
            "request": request, "user": user, "trains": trains,
            "selected_train_id": train_id, "active": "book",
            "classes": list(CLASS_MULTIPLIER.keys()),
            "error": "No seats available on this train",
        })

    multiplier = CLASS_MULTIPLIER.get(travel_class, 1.0)
    fare = math.ceil(train.base_price * multiplier)

    # Generate ticket ID
    last = db.query(Booking).order_by(Booking.id.desc()).first()
    next_num = (last.id + 10001) if last else 10001
    ticket_id = "RW-{}".format(next_num)

    booking = Booking(
        ticket_id=ticket_id,
        user_id=user.id,
        train_id=train.id,
        passenger_name=passenger_name,
        age=age,
        gender=gender,
        travel_class=travel_class,
        travel_date=travel_date,
        seat=Booking.generate_seat(travel_class),
        fare=fare,
        status="confirmed",
    )
    db.add(booking)
    db.commit()
    return RedirectResponse("/tickets?success=Ticket {} booked successfully!".format(ticket_id), status_code=303)


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------
@app.get("/tickets", response_class=HTMLResponse)
def tickets_page(
    request: Request,
    success: Optional[str] = None,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    bookings = (
        db.query(Booking)
        .filter(Booking.user_id == user.id)
        .order_by(Booking.id.desc())
        .all()
    )
    confirmed = [b for b in bookings if b.status == "confirmed"]
    cancelled = [b for b in bookings if b.status == "cancelled"]
    total_spent = sum(b.fare for b in confirmed)

    return templates.TemplateResponse("tickets.html", {
        "request": request, "user": user, "bookings": bookings,
        "confirmed_count": len(confirmed), "cancelled_count": len(cancelled),
        "total_spent": total_spent, "active": "tickets", "success": success,
    })


# ---------------------------------------------------------------------------
# Cancel
# ---------------------------------------------------------------------------
@app.get("/cancel", response_class=HTMLResponse)
def cancel_page(
    request: Request,
    ticket_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    ticket = None
    error = None
    if ticket_id:
        ticket = (
            db.query(Booking)
            .filter(Booking.ticket_id == ticket_id.upper(), Booking.user_id == user.id)
            .first()
        )
        if not ticket:
            error = 'No ticket found with ID "{}"'.format(ticket_id)

    return templates.TemplateResponse("cancel.html", {
        "request": request, "user": user, "ticket": ticket,
        "search_id": ticket_id or "", "error": error, "active": "cancel",
    })


@app.post("/cancel/{ticket_id}")
def cancel_submit(ticket_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse("/login", status_code=303)

    booking = (
        db.query(Booking)
        .filter(Booking.ticket_id == ticket_id, Booking.user_id == user.id)
        .first()
    )
    if not booking:
        raise HTTPException(404, "Ticket not found")

    booking.status = "cancelled"
    db.commit()
    return RedirectResponse("/tickets?success=Ticket {} cancelled. Refund initiated.".format(ticket_id), status_code=303)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
