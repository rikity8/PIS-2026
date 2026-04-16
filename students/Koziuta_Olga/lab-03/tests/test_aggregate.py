import pytest
from datetime import datetime, timedelta
from domain.models import Booking
from domain.aggregates import BookingAggregate
from domain.exceptions import DomainException


class TestBookingAggregate:
    
    def setup_method(self):
        booking = Booking(
            "BK-001", "+375291234567", "M-001", "S-001",
            datetime.now() + timedelta(days=1)
        )
        self.aggregate = BookingAggregate(booking)
    
    def test_aggregate_has_correct_id(self):
        assert self.aggregate.id == "BK-001"
    
    def test_aggregate_initial_status_is_pending(self):
        from domain.value_objects import BookingStatus
        assert self.aggregate.status == BookingStatus.PENDING
    
    def test_aggregate_confirm_success(self):
        self.aggregate.booking.set_confirmation_code("123456")
        self.aggregate.confirm("123456")
        from domain.value_objects import BookingStatus
        assert self.aggregate.status == BookingStatus.CONFIRMED
    
    def test_aggregate_cancel_success(self):
        self.aggregate.cancel("client_cancelled")
        from domain.value_objects import BookingStatus
        assert self.aggregate.status == BookingStatus.CANCELLED
    
    def test_aggregate_returns_events(self):
        self.aggregate.booking.set_confirmation_code("123456")
        self.aggregate.confirm("123456")
        
        events = self.aggregate.get_events()
        assert len(events) == 1
        assert events[0].event_name() == "booking.confirmed"
    
    def test_aggregate_can_clear_events(self):
        self.aggregate.booking.set_confirmation_code("123456")
        self.aggregate.confirm("123456")
        
        self.aggregate.clear_events()
        assert len(self.aggregate.get_events()) == 0