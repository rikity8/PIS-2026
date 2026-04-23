"""Tests for CQRS projection synchronization."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cqrs.write_model.booking import (
    Booking, BookingCreatedEvent, BookingConfirmedEvent, 
    BookingCancelledEvent, BookingStatus
)
from cqrs.read_model.booking_view import BookingView, BookingViewRepository
from cqrs.projection.booking_projection import BookingProjection


class TestBookingProjection:
    
    def setup_method(self):
        self.view_repo = BookingViewRepository()
        self.projection = BookingProjection(self.view_repo)
    
    def create_test_booking(self):
        booking = Booking(
            booking_id="BK-001",
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1),
            client_name="Olga"
        )
        booking.set_confirmation_code("123456")
        return booking
    
    def test_projection_creates_view_on_booking_created(self):
        """Тест: при создании брони создаётся Read Model."""
        booking = self.create_test_booking()
        
        self.projection.process_events(booking.get_events())
        
        view = self.view_repo.find_by_id("BK-001")
        assert view is not None
        assert view.id == "BK-001"
        assert view.client_phone == "+375291234567"
        assert view.status == "pending"
    
    def test_projection_updates_view_on_booking_confirmed(self):
        """Тест: при подтверждении брони обновляется Read Model."""
        # Сначала создаём бронь
        booking = self.create_test_booking()
        self.projection.process_events(booking.get_events())
        
        # Подтверждаем бронь
        booking.confirm("123456")
        self.projection.process_events(booking.get_events())
        
        view = self.view_repo.find_by_id("BK-001")
        assert view.status == "confirmed"
        assert view.confirmed_at is not None
    
    def test_projection_updates_view_on_booking_cancelled(self):
        """Тест: при отмене брони обновляется Read Model."""
        booking = self.create_test_booking()
        self.projection.process_events(booking.get_events())
        
        booking.cancel("client_cancelled")
        self.projection.process_events(booking.get_events())
        
        view = self.view_repo.find_by_id("BK-001")
        assert view.status == "cancelled"
        assert view.cancelled_reason == "client_cancelled"
    
    def test_rebuild_from_booking(self):
        """Тест: перестроение Read Model из агрегата."""
        booking = self.create_test_booking()
        
        self.projection.rebuild_from_booking(booking)
        
        view = self.view_repo.find_by_id("BK-001")
        assert view is not None
        assert view.status == "pending"
    
    def test_view_repository_find_by_client_phone(self):
        """Тест: поиск Read Model по номеру телефона."""
        booking = self.create_test_booking()
        self.projection.process_events(booking.get_events())
        
        views = self.view_repo.find_by_client_phone("+375291234567")
        assert len(views) == 1
        assert views[0].id == "BK-001"
    
    def test_view_repository_find_active(self):
        """Тест: поиск активных броней."""
        booking1 = Booking(
            "BK-001", "+375291234567", "M-001", "S-001",
            datetime.now() + timedelta(days=1)
        )
        booking2 = Booking(
            "BK-002", "+375299999999", "M-002", "S-002",
            datetime.now() + timedelta(days=2)
        )
        
        self.projection.process_events(booking1.get_events())
        self.projection.process_events(booking2.get_events())
        
        active = self.view_repo.find_active()
        assert len(active) == 2
    
    def test_view_computed_fields(self):
        """Тест: вычисляемые поля Read Model."""
        slot_time = datetime.now() + timedelta(hours=2)
        view = BookingView(
            id="BK-001",
            client_phone="+375291234567",
            client_name=None,
            master_id="M-001",
            service_id="S-001",
            slot_time=slot_time,
            status="confirmed",
            created_at=datetime.now()
        )
        
        assert view.can_be_cancelled is True
        assert view.time_until_start_hours is not None
        assert view.time_until_start_hours > 0
    
    def test_view_repository_get_all(self):
        """Тест: получение всех Read Model."""
        booking = self.create_test_booking()
        self.projection.process_events(booking.get_events())
        
        all_views = self.view_repo.get_all()
        assert len(all_views) == 1


class TestBookingViewSerialization:
    
    def test_view_to_dict(self):
        """Тест: сериализация Read Model в JSON."""
        slot_time = datetime.now() + timedelta(days=1)
        view = BookingView(
            id="BK-001",
            client_phone="+375291234567",
            client_name="Olga",
            master_id="M-001",
            service_id="S-001",
            slot_time=slot_time,
            status="pending",
            created_at=datetime.now()
        )
        
        result = view.to_dict()
        assert result["id"] == "BK-001"
        assert result["client_phone"] == "+375291234567"
        assert result["client_name"] == "Olga"
        assert result["status"] == "pending"
        assert "slot_time" in result