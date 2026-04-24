from fastapi import FastAPI
import uuid
import random

app = FastAPI(title="Booking Service")

bookings_db = {}


@app.post("/api/bookings")
async def create_booking(client_phone: str, master_id: str, service_id: str):
    booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
    code = f"{random.randint(0, 999999):06d}"
    
    bookings_db[booking_id] = {
        "id": booking_id,
        "client_phone": client_phone,
        "master_id": master_id,
        "service_id": service_id,
        "status": "pending",
        "code": code
    }
    
    return {"booking_id": booking_id, "status": "pending", "code": code}


@app.get("/api/bookings/{booking_id}")
async def get_booking(booking_id: str):
    return bookings_db.get(booking_id, {"error": "not found"})


@app.get("/health")
async def health():
    return {"status": "healthy"}