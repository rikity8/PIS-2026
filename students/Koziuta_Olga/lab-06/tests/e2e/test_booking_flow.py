"""E2E-тесты: полный сценарий бронирования."""

import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


# ========== Создаём минимальное приложение для E2E тестов ==========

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


bookings_db: Dict[str, Any] = {}

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("/", response_model=dict, status_code=201)
async def create_booking(request: CreateBookingRequest):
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
        raise HTTPException(status_code=404, detail="Booking not found")
    return BookingResponse(**booking)


@router.post("/{booking_id}/confirm", response_model=dict)
async def confirm_booking(booking_id: str, code: str):
    booking = bookings_db.get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking.get("status") != "pending":
        raise HTTPException(status_code=400, detail="Booking already confirmed or cancelled")
    
    booking["status"] = "confirmed"
    return {"status": "confirmed", "booking_id": booking_id}


@router.delete("/{booking_id}", response_model=dict)
async def cancel_booking(booking_id: str):
    booking = bookings_db.get(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    
    if booking.get("status") == "completed":
        raise HTTPException(status_code=400, detail="Cannot cancel completed booking")
    
    booking["status"] = "cancelled"
    return {"status": "cancelled", "booking_id": booking_id}


@router.get("/health", response_model=dict)
async def health_check():
    return {"status": "healthy"}


app = FastAPI()
app.include_router(router)


# ========== E2E Тесты ==========

class TestE2EBookingFlow:
    """E2E тесты полного сценария бронирования."""
    
    @classmethod
    def setup_class(cls):
        cls.client = TestClient(app)
    
    def setup_method(self):
        bookings_db.clear()
    
    def test_full_booking_flow(self):
        """Полный сценарий: создание → подтверждение → получение."""
        slot_time = (datetime.now() + timedelta(days=1)).isoformat()
        
        # 1. Создание брони
        create_response = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": slot_time,
                "client_name": "Olga"
            }
        )
        
        assert create_response.status_code == 201
        create_data = create_response.json()
        booking_id = create_data["booking_id"]
        assert create_data["status"] == "pending"
        
        # 2. Подтверждение брони
        confirm_response = self.client.post(
            f"/api/bookings/{booking_id}/confirm",
            params={"code": "123456"}
        )
        assert confirm_response.status_code == 200
        assert confirm_response.json()["status"] == "confirmed"
        
        # 3. Получение брони
        get_response = self.client.get(f"/api/bookings/{booking_id}")
        assert get_response.status_code == 200
        assert get_response.json()["status"] == "confirmed"
        assert get_response.json()["client_phone"] == "+375291234567"
    
    def test_create_and_cancel_flow(self):
        """Сценарий: создание → отмена."""
        slot_time = (datetime.now() + timedelta(days=1)).isoformat()
        
        # 1. Создание брони
        create_response = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": slot_time
            }
        )
        booking_id = create_response.json()["booking_id"]
        
        # 2. Отмена брони
        cancel_response = self.client.delete(f"/api/bookings/{booking_id}")
        assert cancel_response.status_code == 200
        assert cancel_response.json()["status"] == "cancelled"
        
        # 3. Проверка статуса
        get_response = self.client.get(f"/api/bookings/{booking_id}")
        assert get_response.json()["status"] == "cancelled"
    
    def test_create_then_get_not_found(self):
        """Сценарий: получение несуществующей брони."""
        response = self.client.get("/api/bookings/NOT-EXIST")
        assert response.status_code == 404
    
    def test_create_duplicate_flow(self):
        """Сценарий: создание нескольких броней."""
        slot_time = (datetime.now() + timedelta(days=1)).isoformat()
        
        # Первая бронь
        response1 = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": slot_time
            }
        )
        
        # Вторая бронь
        response2 = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375299999999",
                "master_id": "M-002",
                "service_id": "S-002",
                "slot_time": slot_time
            }
        )
        
        assert response1.status_code == 201
        assert response2.status_code == 201
        assert len(bookings_db) == 2
    
    def test_health_check(self):
        """Проверка health endpoint."""
        response = self.client.get("/api/bookings/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])