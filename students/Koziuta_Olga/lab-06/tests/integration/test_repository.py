"""Интеграционные тесты для репозитория."""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Optional, List


# ========== InMemory Repository ==========

class InMemoryBookingRepository:
    def __init__(self):
        self._bookings: Dict[str, dict] = {}
    
    def save(self, booking_id: str, booking_data: dict) -> None:
        self._bookings[booking_id] = booking_data
    
    def find_by_id(self, booking_id: str) -> Optional[dict]:
        return self._bookings.get(booking_id)
    
    def find_by_client_phone(self, phone: str, limit: int = 10) -> List[dict]:
        result = []
        for booking in self._bookings.values():
            if booking.get("client_phone") == phone:
                result.append(booking)
                if len(result) >= limit:
                    break
        return result
    
    def delete(self, booking_id: str) -> bool:
        if booking_id in self._bookings:
            del self._bookings[booking_id]
            return True
        return False
    
    def get_all(self) -> List[dict]:
        return list(self._bookings.values())


# ========== Тесты ==========

class TestInMemoryBookingRepository:
    
    def setup_method(self):
        self.repo = InMemoryBookingRepository()
    
    def test_save_and_find_by_id(self):
        booking_data = {
            "id": "BK-001",
            "client_phone": "+375291234567",
            "master_id": "M-001",
            "service_id": "S-001",
            "slot_time": datetime.now() + timedelta(days=1),
            "status": "pending",
            "created_at": datetime.now()
        }
        
        self.repo.save("BK-001", booking_data)
        result = self.repo.find_by_id("BK-001")
        
        assert result is not None
        assert result["id"] == "BK-001"
        assert result["client_phone"] == "+375291234567"
    
    def test_find_by_id_not_found(self):
        result = self.repo.find_by_id("NOT-EXIST")
        assert result is None
    
    def test_find_by_client_phone(self):
        booking1 = {
            "id": "BK-001",
            "client_phone": "+375291234567",
            "master_id": "M-001",
            "service_id": "S-001",
            "slot_time": datetime.now() + timedelta(days=1),
            "status": "pending",
            "created_at": datetime.now()
        }
        booking2 = {
            "id": "BK-002",
            "client_phone": "+375291234567",
            "master_id": "M-002",
            "service_id": "S-002",
            "slot_time": datetime.now() + timedelta(days=2),
            "status": "pending",
            "created_at": datetime.now()
        }
        
        self.repo.save("BK-001", booking1)
        self.repo.save("BK-002", booking2)
        
        results = self.repo.find_by_client_phone("+375291234567")
        assert len(results) == 2
    
    def test_delete_booking(self):
        booking_data = {
            "id": "BK-001",
            "client_phone": "+375291234567",
            "master_id": "M-001",
            "service_id": "S-001",
            "slot_time": datetime.now(),
            "status": "pending",
            "created_at": datetime.now()
        }
        
        self.repo.save("BK-001", booking_data)
        assert self.repo.find_by_id("BK-001") is not None
        
        result = self.repo.delete("BK-001")
        assert result is True
        assert self.repo.find_by_id("BK-001") is None
    
    def test_delete_not_found(self):
        result = self.repo.delete("NOT-EXIST")
        assert result is False
    
    def test_get_all(self):
        self.repo.save("BK-001", {"id": "BK-001", "client_phone": "+375291234567"})
        self.repo.save("BK-002", {"id": "BK-002", "client_phone": "+375299999999"})
        
        all_bookings = self.repo.get_all()
        assert len(all_bookings) == 2