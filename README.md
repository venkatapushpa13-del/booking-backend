# Booking Backend

Booking backend for limited-capacity events - no overbooking, fair FIFO, idempotent booking with FastAPI + PostgreSQL.

Live: https://booking-backend-sf2l.onrender.com/
Docs: https://booking-backend-sf2l.onrender.com/docs

## Run
pip install -r requirements.txt
uvicorn app.main:app --reload

## APIs
- GET / - Health check
- GET /docs - Swagger UI
- POST /events - Create event
- GET /events/{id} - Get event
- POST /bookings - Create booking
- GET /bookings/{id} - Get booking
