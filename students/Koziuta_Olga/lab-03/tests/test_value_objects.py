import pytest
from datetime import datetime, timedelta
from domain.value_objects import PhoneNumber, TimeSlot, BookingStatus


class TestPhoneNumber:
    
    def test_valid_phone_number(self):
        phone = PhoneNumber("+375291234567")
        assert phone.get_e164() == "+375291234567"
    
    def test_phone_without_plus_raises_exception(self):
        with pytest.raises(ValueError):
            PhoneNumber("375291234567")
    
    def test_phone_with_letters_raises_exception(self):
        with pytest.raises(ValueError):
            PhoneNumber("+375ABC4567")
    
    def test_phone_too_short_raises_exception(self):
        with pytest.raises(ValueError):
            PhoneNumber("+123")
    
    def test_phone_masking(self):
        phone = PhoneNumber("+375291234567")
        assert phone.mask() == "+375****567"


class TestTimeSlot:
    
    def test_valid_time_slot(self):
        start = datetime.now() + timedelta(days=1)
        end = start + timedelta(hours=1)
        slot = TimeSlot(start, end)
        assert slot.duration_minutes() == 60
    
    def test_start_in_past_raises_exception(self):
        start = datetime.now() - timedelta(hours=1)
        end = start + timedelta(hours=1)
        with pytest.raises(ValueError):
            TimeSlot(start, end)
    
    def test_end_before_start_raises_exception(self):
        start = datetime.now() + timedelta(days=1)
        end = start - timedelta(hours=1)
        with pytest.raises(ValueError):
            TimeSlot(start, end)
    
    def test_duration_too_long_raises_exception(self):
        start = datetime.now() + timedelta(days=1)
        end = start + timedelta(hours=5)
        with pytest.raises(ValueError):
            TimeSlot(start, end)
    
    def test_overlapping_slots(self):
        start1 = datetime.now() + timedelta(days=1)
        end1 = start1 + timedelta(hours=2)
        slot1 = TimeSlot(start1, end1)
        
        start2 = start1 + timedelta(hours=1)
        end2 = start2 + timedelta(hours=2)
        slot2 = TimeSlot(start2, end2)
        
        assert slot1.overlaps_with(slot2) is True


class TestBookingStatus:
    
    def test_pending_can_be_confirmed(self):
        assert BookingStatus.PENDING.can_be_confirmed() is True
    
    def test_confirmed_cannot_be_confirmed(self):
        assert BookingStatus.CONFIRMED.can_be_confirmed() is False
    
    def test_pending_can_be_cancelled(self):
        assert BookingStatus.PENDING.can_be_cancelled() is True
    
    def test_completed_cannot_be_cancelled(self):
        assert BookingStatus.COMPLETED.can_be_cancelled() is False
    
    def test_pending_is_active(self):
        assert BookingStatus.PENDING.is_active() is True
    
    def test_expired_is_not_active(self):
        assert BookingStatus.EXPIRED.is_active() is False