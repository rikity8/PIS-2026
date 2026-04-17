"""Tests for GetBookingHandler."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock

from application.query.get_booking_query import GetBookingQuery
from application.query.handlers.get_booking_handler import GetBookingHandler
from domain.models.booking import Booking
from domain.value_objects.booking_status import BookingStatus


class TestGetBookingHandler:
    
    def setup_method(self):
        """Подготовка перед каждым тестом."""
        self.mock_booking_repo = Mock()
        self.handler = GetBookingHandler(self.mock_booking_repo)
        
        # Создаём тестовую бронь
        self.test_booking = Booking(
            booking_id="BK-001",
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1)
        )
    
    def test_get_booking_success(self):
        """Тест успешного получения брони."""
        self.mock_booking_repo.find_by_id.return_value = self.test_booking
        
        query = GetBookingQuery(booking_id="BK-001")
        result = self.handler.handle(query)
        
        assert result is not None
        assert result["id"] == "BK-001"
        assert result["client_phone"] == "+375291234567"
        assert result["master_id"] == "M-001"
        assert result["status"] == BookingStatus.PENDING.value
    
    def test_get_booking_not_found(self):
        """Тест: бронь не найдена."""
        self.mock_booking_repo.find_by_id.return_value = None
        
        query = GetBookingQuery(booking_id="BK-999")
        result = self.handler.handle(query)
        
        assert result is None
    
    def test_get_booking_empty_id(self):
        """Тест: пустой ID."""
        with pytest.raises(ValueError, match="не может быть пустым"):
            GetBookingQuery(booking_id="")