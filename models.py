import random
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    bookings = relationship("Booking", back_populates="user")


class Train(Base):
    __tablename__ = "trains"

    id = Column(Integer, primary_key=True, index=True)
    number = Column(String, unique=True, nullable=False)
    name = Column(String, nullable=False)
    from_station = Column(String, nullable=False)
    to_station = Column(String, nullable=False)
    departure = Column(String, nullable=False)
    arrival = Column(String, nullable=False)
    duration = Column(String, nullable=False)
    base_price = Column(Float, nullable=False)
    total_seats = Column(Integer, nullable=False)

    bookings = relationship("Booking", back_populates="train")

    @property
    def available_seats(self):
        confirmed = [b for b in self.bookings if b.status == "confirmed"]
        return self.total_seats - len(confirmed)


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String, unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    train_id = Column(Integer, ForeignKey("trains.id"), nullable=False)
    passenger_name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String, nullable=False)
    travel_class = Column(String, nullable=False)
    travel_date = Column(String, nullable=False)
    seat = Column(String, nullable=False)
    fare = Column(Float, nullable=False)
    status = Column(String, default="confirmed")
    booked_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="bookings")
    train = relationship("Train", back_populates="bookings")

    @staticmethod
    def generate_seat(travel_class: str) -> str:
        prefix = travel_class[0].upper()
        return f"{prefix}{random.randint(1, 72)}"


CLASS_MULTIPLIER = {
    "Sleeper": 1.0,
    "AC 3-Tier": 1.5,
    "AC 2-Tier": 2.0,
    "AC 1st Class": 3.0,
}

SEED_TRAINS = [
    {"number": "12301", "name": "Rajdhani Express", "from_station": "New Delhi", "to_station": "Mumbai Central", "departure": "16:55", "arrival": "08:35", "duration": "15h 40m", "base_price": 890, "total_seats": 120},
    {"number": "12951", "name": "Mumbai Rajdhani", "from_station": "Mumbai Central", "to_station": "New Delhi", "departure": "17:40", "arrival": "08:35", "duration": "14h 55m", "base_price": 920, "total_seats": 100},
    {"number": "12259", "name": "Duronto Express", "from_station": "New Delhi", "to_station": "Ahmedabad", "departure": "23:00", "arrival": "09:10", "duration": "10h 10m", "base_price": 650, "total_seats": 150},
    {"number": "12627", "name": "Karnataka Express", "from_station": "New Delhi", "to_station": "Bangalore", "departure": "21:15", "arrival": "06:40", "duration": "33h 25m", "base_price": 780, "total_seats": 200},
    {"number": "12381", "name": "Poorva Express", "from_station": "New Delhi", "to_station": "Howrah", "departure": "20:05", "arrival": "19:55", "duration": "23h 50m", "base_price": 720, "total_seats": 180},
    {"number": "12431", "name": "Trivandrum Rajdhani", "from_station": "New Delhi", "to_station": "Trivandrum", "departure": "10:55", "arrival": "05:15", "duration": "42h 20m", "base_price": 1100, "total_seats": 80},
]
