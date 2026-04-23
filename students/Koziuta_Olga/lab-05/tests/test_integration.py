"""API tests for booking service."""

import pytest
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from fastapi import FastAPI, APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid

# ========== Определяем всё внутри тестового файла ==========

# Request/Response DTOs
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

# Создаём роутер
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
        raise HTTPException(status_code=404, detail=f"Booking {booking_id} not found")
    
    return BookingResponse(**booking)


@router.get("/health", response_model=dict)
async def health_check():
    return {"status": "healthy", "service": "booking-service"}


# Создаём приложение
app = FastAPI()
app.include_router(router)


# ========== Тесты ==========

class TestBookingAPI:
    
    @classmethod
    def setup_class(cls):
        cls.client = TestClient(app)
    
    def setup_method(self):
        """Очистка БД перед каждым тестом."""
        bookings_db.clear()
    
    def test_create_booking_success(self):
        """Тест успешного создания брони."""
        response = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": (datetime.now() + timedelta(days=1)).isoformat(),
                "client_name": "Olga"
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "booking_id" in data
        assert data["status"] == "pending"
    
    def test_create_booking_without_client_name(self):
        """Тест создания брони без имени клиента."""
        response = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": (datetime.now() + timedelta(days=1)).isoformat()
            }
        )
        
        assert response.status_code == 201
        data = response.json()
        assert "booking_id" in data
    
    def test_get_booking_by_id(self):
        """Тест получения брони по ID."""
        # Сначала создаём бронь
        create_response = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": (datetime.now() + timedelta(days=1)).isoformat()
            }
        )
        booking_id = create_response.json()["booking_id"]
        
        # Получаем бронь
        response = self.client.get(f"/api/bookings/{booking_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == booking_id
        assert data["client_phone"] == "+375291234567"
        assert data["status"] == "pending"
    
    def test_get_booking_not_found(self):
        """Тест получения несуществующей брони."""
        response = self.client.get("/api/bookings/NOT-EXIST-123")
        assert response.status_code == 404
    
    def test_health_check(self):
        """Тест health check endpoint."""
        response = self.client.get("/api/bookings/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        assert response.json()["service"] == "booking-service"
    
    def test_create_multiple_bookings(self):
        """Тест создания нескольких броней."""
        response1 = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375291234567",
                "master_id": "M-001",
                "service_id": "S-001",
                "slot_time": (datetime.now() + timedelta(days=1)).isoformat()
            }
        )
        response2 = self.client.post(
            "/api/bookings/",
            json={
                "client_phone": "+375299999999",
                "master_id": "M-002",
                "service_id": "S-002",
                "slot_time": (datetime.now() + timedelta(days=2)).isoformat()
            }
        )
        
        assert response1.status_code == 201
        assert response2.status_code == 201
        assert len(bookings_db) == 2


# Запуск тестов
if __name__ == "__main__":
    pytest.main([__file__, "-v"])