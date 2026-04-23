"""REST API controller for booking endpoints."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


class CreateBookingRequest(BaseModel):
    client_phone: str
    master_id: str
    service_id: str
    slot_time: datetime
    client_name: Optional[str] = None


class BookingResponse(BaseModel):
    id: str
    client_phone: str
    master_id: str
    service_id: str
    slot_time: datetime
    status: str
    created_at: datetime


# In-memory storage
bookings_db: Dict[str, Any] = {}


@router.post("/", response_model=dict, status_code=201)
async def create_booking(request: CreateBookingRequest):
    import uuid
    booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
    
    bookings_db[booking_id] = {
        "id": booking_id,
        "client_phone": request.client_phone,
        "master_id": request.master_id,
        "service_id": request.service_id,
        "slot_time": request.slot_time,
        "status": "pending",
        "created_at": datetime.now()
    }
    
    return {"booking_id": booking_id, "status": "pending"}


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(booking_id: str):
    booking = bookings_db.get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail=f"Booking {booking_id} not found")
    
    return BookingResponse(**booking)


@router.get("/health", response_model=dict)
async def health_check():
    return {"status": "healthy", "service": "booking-service"}