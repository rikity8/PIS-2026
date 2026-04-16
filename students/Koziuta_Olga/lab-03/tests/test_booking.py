import pytest
from datetime import datetime, timedelta
from domain.models import Booking
from domain.exceptions import DomainException
from domain.value_objects import BookingStatus


class TestBooking:
    
    def setup_method(self):
        self.booking_id = "BK-001"
        self.client_phone = "+375291234567"
        self.master_id = "M-001"
        self.service_id = "S-001"
        self.slot_time = datetime.now() + timedelta(days=1)
    
    def create_booking(self):
        return Booking(
            self.booking_id, self.client_phone, self.master_id,
            self.service_id, self.slot_time
        )
    
    def test_booking_created_with_pending_status(self):
        booking = self.create_booking()
        assert booking.status == BookingStatus.PENDING
        assert booking.is_active() is True
    
    def test_set_confirmation_code_success(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        # Код установлен, проверяем через confirm
    
    def test_confirm_with_correct_code(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        assert booking.status == BookingStatus.CONFIRMED
    
    def test_confirm_with_incorrect_code_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        
        with pytest.raises(DomainException) as exc:
            booking.confirm("wrong")
        assert exc.value.code == "INVALID_CODE"
        assert booking.status == BookingStatus.PENDING
    
    def test_confirm_expired_booking_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        
        # Мокаем время создания
        booking._created_at = datetime.now() - timedelta(minutes=15)
        
        with pytest.raises(DomainException) as exc:
            booking.confirm("123456")
        assert exc.value.code == "BOOKING_EXPIRED"
        assert booking.status == BookingStatus.EXPIRED
    
    def test_cancel_pending_booking_success(self):
        booking = self.create_booking()
        booking.cancel("client_cancelled")
        assert booking.status == BookingStatus.CANCELLED
    
    def test_cancel_already_cancelled_booking_raises_exception(self):
        booking = self.create_booking()
        booking.cancel("client_cancelled")
        
        with pytest.raises(DomainException) as exc:
            booking.cancel("client_cancelled")
        assert exc.value.code == "ALREADY_CANCELLED"
    
    def test_complete_confirmed_booking_success(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        booking.complete()
        assert booking.status == BookingStatus.COMPLETED
    
    def test_complete_pending_booking_raises_exception(self):
        booking = self.create_booking()
        
        with pytest.raises(DomainException) as exc:
            booking.complete()
        assert exc.value.code == "COMPLETE_NOT_ALLOWED"
    
    def test_booking_raises_event_when_confirmed(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        
        events = booking.events
        assert len(events) == 1
        assert events[0].event_name() == "booking.confirmed"