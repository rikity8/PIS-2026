"""Tests for gRPC server and client."""

import pytest
import grpc
from datetime import datetime, timedelta
import threading
import time

# Импорты для тестов
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestGrpcServer:
    """Тесты для gRPC сервера."""
    
    def setup_method(self):
        """Подготовка перед тестами."""
        from grpc.server import bookings_db, subscribers
        bookings_db.clear()
        subscribers.clear()
    
    def test_create_booking(self):
        """Тест создания брони."""
        from grpc.server import BookingServicer
        
        class MockRequest:
            client_phone = "+375291234567"
            client_name = "Olga"
            master_id = "M-001"
            service_id = "S-001"
            slot_time = (datetime.now() + timedelta(days=1)).isoformat()
        
        servicer = BookingServicer()
        response = servicer.CreateBooking(MockRequest(), None)
        
        assert response.booking_id.startswith("BK-")
        assert response.status == "pending"
        assert len(response.confirmation_code) == 6
    
    def test_get_booking_not_found(self):
        """Тест получения несуществующей брони."""
        from grpc.server import BookingServicer
        
        class MockRequest:
            booking_id = "NOT-EXIST"
        
        class MockContext:
            def set_code(self, code):
                self.code = code
            def set_details(self, details):
                self.details = details
        
        servicer = BookingServicer()
        context = MockContext()
        response = servicer.GetBooking(MockRequest(), context)
        
        assert response is None
        assert context.code == grpc.StatusCode.NOT_FOUND
    
    def test_confirm_booking_with_wrong_code(self):
        """Тест подтверждения с неверным кодом."""
        from grpc.server import BookingServicer, bookings_db
        
        # Сначала создаём бронь
        bookings_db["BK-001"] = {
            "id": "BK-001",
            "confirmation_code": "123456",
            "status": "pending"
        }
        
        class MockRequest:
            booking_id = "BK-001"
            confirmation_code = "wrong"
        
        servicer = BookingServicer()
        response = servicer.ConfirmBooking(MockRequest(), None)
        
        assert response.success is False
        assert "Invalid" in response.message


class TestGrpcClient:
    """Тесты для gRPC клиента."""
    
    def test_client_initialization(self):
        """Тест инициализации клиента."""
        from grpc.client import BookingServiceClient
        
        client = BookingServiceClient()
        assert client is not None
    
    def test_create_booking_mock(self):
        """Тест создания брони (mock)."""
        from grpc.client import BookingServiceClient
        
        client = BookingServiceClient()
        booking_id, code = client.create_booking(
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=(datetime.now() + timedelta(days=1)).isoformat()
        )
        
        assert booking_id is not None
        assert len(code) == 6


if __name__ == "__main__":
    pytest.main([__file__, "-v"])