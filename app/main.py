from fastapi import FastAPI, Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from .database import get_db

app = FastAPI(title="Fair Booking Backend")

class BookingRequest(BaseModel):
    event_id: int
    user_id: str
    seats: int = 1

@app.post("/book")
def book_seat(
    req: BookingRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: Session = Depends(get_db)
):
    existing = db.execute(
        text("SELECT * FROM bookings WHERE idempotency_key = :key"),
        {"key": idempotency_key}
    ).fetchone()
    if existing:
        return {"status": "already_booked", "booking_id": existing[0], "message": "Retry, returning original booking"}

    try:
        event = db.execute(
            text("SELECT * FROM events WHERE id = :id FOR UPDATE"),
            {"id": req.event_id}
        ).fetchone()
        if not event:
            raise HTTPException(404, "Event not found")
        
        available = event[3]
        if available < req.seats:
            raise HTTPException(409, f"Only {available} seats left")

        db.execute(
            text("UPDATE events SET available_seats = available_seats - :s WHERE id = :id"),
            {"s": req.seats, "id": req.event_id}
        )
        result = db.execute(
            text("INSERT INTO bookings (event_id, user_id, seats_booked, idempotency_key) VALUES (:e, :u, :s, :k) RETURNING id"),
            {"e": req.event_id, "u": req.user_id, "s": req.seats, "k": idempotency_key}
        )
        booking_id = result.fetchone()[0]
        db.commit()
        return {"status": "confirmed", "booking_id": booking_id, "seats_left": available - req.seats}
    
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        if "unique" in str(e).lower():
            return {"status": "already_booked", "message": "Concurrent retry detected"}
        raise HTTPException(500, str(e))

@app.get("/events/{event_id}")
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.execute(text("SELECT * FROM events WHERE id = :id"), {"id": event_id}).fetchone()
    if not event:
        raise HTTPException(404, "Event not found")
    return {"id": event[0], "name": event[1], "total": event[2], "available": event[3]}

@app.get("/")
def home():
    return {"message": "Booking Backend Running"}
