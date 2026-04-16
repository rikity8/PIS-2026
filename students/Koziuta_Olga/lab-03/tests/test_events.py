import pytest
from datetime import datetime
from domain.events import BookingConfirmedEvent, DomainEvent


class TestBookingConfirmedEvent:
    
    def setup_method(self):
        self.event = BookingConfirmedEvent(
            booking_id="BK-001",
            client_phone="+375291234567",
            master_id="M-001",
            slot_time=datetime.now()
        )
    
    def test_event_has_correct_booking_id(self):
        assert self.event.booking_id == "BK-001"
    
    def test_event_has_correct_client_phone(self):
        assert self.event.client_phone == "+375291234567"
    
    def test_event_has_correct_master_id(self):
        assert self.event.master_id == "M-001"
    
    def test_event_has_correct_name(self):
        assert self.event.event_name() == "booking.confirmed"
    
    def test_event_has_occurred_at(self):
        assert isinstance(self.event.occurred_at(), datetime)
    
    def test_event_implements_interface(self):
        assert isinstance(self.event, DomainEvent)