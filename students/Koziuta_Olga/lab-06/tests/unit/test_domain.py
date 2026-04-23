"""Юнит-тесты для доменного слоя."""

import pytest
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, List
from dataclasses import dataclass


# ========== Доменные модели (копия из lab-03) ==========

class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    COMPLETED = "completed"


class SlotStatus(str, Enum):
    FREE = "free"
    LOCKED = "locked"
    BOOKED = "booked"


class Booking:
    def __init__(self, booking_id: str, client_phone: str, master_id: str,
                 service_id: str, slot_time: datetime, client_name: str = None):
        self._id = booking_id
        self._client_phone = client_phone
        self._client_name = client_name
        self._master_id = master_id
        self._service_id = service_id
        self._slot_time = slot_time
        self._status = BookingStatus.PENDING
        self._created_at = datetime.now()
        self._confirmed_at: Optional[datetime] = None
        self._cancelled_at: Optional[datetime] = None
        self._cancelled_reason: Optional[str] = None
        self._confirmation_code: Optional[str] = None
    
    def set_confirmation_code(self, code: str) -> None:
        self._confirmation_code = code
    
    def confirm(self, code: str) -> None:
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Бронь должна быть в статусе PENDING")
        
        elapsed = (datetime.now() - self._created_at).total_seconds() / 60
        if elapsed > 10:
            self._status = BookingStatus.EXPIRED
            raise Exception("Booking expired")
        
        if self._confirmation_code != code:
            raise Exception("Invalid code")
        
        self._status = BookingStatus.CONFIRMED
        self._confirmed_at = datetime.now()
    
    def cancel(self, reason: str) -> None:
        if self._status == BookingStatus.COMPLETED:
            raise Exception("Нельзя отменить завершённую бронь")
        if self._status == BookingStatus.CANCELLED:
            raise Exception("Бронь уже отменена")
        self._status = BookingStatus.CANCELLED
        self._cancelled_at = datetime.now()
        self._cancelled_reason = reason
    
    def complete(self) -> None:
        if self._status != BookingStatus.CONFIRMED:
            raise Exception("Нельзя завершить бронь в статусе {self._status}")
        self._status = BookingStatus.COMPLETED
    
    def is_active(self) -> bool:
        return self._status in [BookingStatus.PENDING, BookingStatus.CONFIRMED]
    
    @property
    def id(self) -> str:
        return self._id
    
    @property
    def status(self) -> BookingStatus:
        return self._status
    
    @property
    def client_phone(self) -> str:
        return self._client_phone
    
    @property
    def slot_time(self) -> datetime:
        return self._slot_time
    
    @property
    def created_at(self) -> datetime:
        return self._created_at
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Booking):
            return False
        return self._id == other._id


class Slot:
    def __init__(self, slot_id: str, master_id: str, start_time: datetime, end_time: datetime):
        self.id = slot_id
        self.master_id = master_id
        self.start_time = start_time
        self.end_time = end_time
        self._status = SlotStatus.FREE
        self._locked_by: Optional[str] = None
        self._locked_until: Optional[datetime] = None
    
    def is_free(self) -> bool:
        if self._status == SlotStatus.FREE:
            return True
        if self._status == SlotStatus.LOCKED and self._locked_until:
            if datetime.now() > self._locked_until:
                self._status = SlotStatus.FREE
                return True
        return False
    
    def lock(self, booking_id: str, ttl_minutes: int = 10) -> bool:
        if not self.is_free():
            return False
        self._status = SlotStatus.LOCKED
        self._locked_by = booking_id
        self._locked_until = datetime.now() + timedelta(minutes=ttl_minutes)
        return True
    
    def unlock(self) -> bool:
        if self._status == SlotStatus.LOCKED:
            self._status = SlotStatus.FREE
            self._locked_by = None
            self._locked_until = None
            return True
        return False
    
    def confirm(self, booking_id: str) -> bool:
        if self._status == SlotStatus.LOCKED and self._locked_by == booking_id:
            self._status = SlotStatus.BOOKED
            return True
        return False
    
    @property
    def status(self) -> SlotStatus:
        return self._status


@dataclass(frozen=True)
class PhoneNumber:
    number: str
    
    def __post_init__(self):
        if not self.number.startswith('+'):
            raise ValueError(f"Номер должен начинаться с '+'")
        digits = self.number[1:]
        if not digits.isdigit():
            raise ValueError(f"После '+' должны быть только цифры")
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError(f"Номер должен содержать 10-15 цифр")
    
    def get_e164(self) -> str:
        return self.number
    
    def mask(self) -> str:
        digits = self.number[1:]
        return f"+{digits[:3]}****{digits[-2:]}"


@dataclass(frozen=True)
class TimeSlot:
    start_time: datetime
    end_time: datetime
    
    def __post_init__(self):
        if self.start_time < datetime.now():
            raise ValueError("Время начала не может быть в прошлом")
        if self.end_time <= self.start_time:
            raise ValueError("Время окончания должно быть позже времени начала")
        duration = (self.end_time - self.start_time).total_seconds() / 3600
        if duration > 4:
            raise ValueError(f"Длительность не может превышать 4 часа")
    
    def duration_minutes(self) -> int:
        return int((self.end_time - self.start_time).total_seconds() / 60)
    
    def overlaps_with(self, other: 'TimeSlot') -> bool:
        return (self.start_time < other.end_time and 
                self.end_time > other.start_time)


# ========== Тесты ==========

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
        assert booking._confirmation_code == "123456"
    
    def test_confirm_with_correct_code(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        assert booking.status == BookingStatus.CONFIRMED
    
    def test_confirm_with_incorrect_code_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        
        with pytest.raises(Exception):
            booking.confirm("wrong")
        assert booking.status == BookingStatus.PENDING
    
    def test_confirm_expired_booking_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking._created_at = datetime.now() - timedelta(minutes=15)
        
        with pytest.raises(Exception):
            booking.confirm("123456")
        assert booking.status == BookingStatus.EXPIRED
    
    def test_cancel_pending_booking_success(self):
        booking = self.create_booking()
        booking.cancel("client_cancelled")
        assert booking.status == BookingStatus.CANCELLED
    
    def test_cancel_already_cancelled_booking_raises_exception(self):
        booking = self.create_booking()
        booking.cancel("client_cancelled")
        
        with pytest.raises(Exception):
            booking.cancel("client_cancelled")
    
    def test_complete_confirmed_booking_success(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        booking.complete()
        assert booking.status == BookingStatus.COMPLETED
    
    def test_complete_pending_booking_raises_exception(self):
        booking = self.create_booking()
        
        with pytest.raises(Exception):
            booking.complete()
    
    def test_booking_equality_by_id(self):
        booking1 = Booking("BK-001", "+375291234567", "M-001", "S-001", datetime.now())
        booking2 = Booking("BK-001", "+375299999999", "M-002", "S-002", datetime.now())
        booking3 = Booking("BK-002", "+375291234567", "M-001", "S-001", datetime.now())
        
        assert booking1 == booking2
        assert booking1 != booking3


class TestSlot:
    
    def setup_method(self):
        self.start = datetime.now() + timedelta(days=1)
        self.end = self.start + timedelta(hours=1)
    
    def create_slot(self):
        return Slot("SL-001", "M-001", self.start, self.end)
    
    def test_slot_created_free(self):
        slot = self.create_slot()
        assert slot.status == SlotStatus.FREE
        assert slot.is_free() is True
    
    def test_lock_slot_success(self):
        slot = self.create_slot()
        result = slot.lock("BK-001", 10)
        assert result is True
        assert slot.status == SlotStatus.LOCKED
        assert slot.is_free() is False
    
    def test_lock_already_locked_slot_fails(self):
        slot = self.create_slot()
        slot.lock("BK-001", 10)
        result = slot.lock("BK-002", 10)
        assert result is False
    
    def test_unlock_slot_success(self):
        slot = self.create_slot()
        slot.lock("BK-001", 10)
        result = slot.unlock()
        assert result is True
        assert slot.status == SlotStatus.FREE
    
    def test_confirm_locked_slot_success(self):
        slot = self.create_slot()
        slot.lock("BK-001", 10)
        result = slot.confirm("BK-001")
        assert result is True
        assert slot.status == SlotStatus.BOOKED
    
    def test_confirm_with_wrong_booking_id_fails(self):
        slot = self.create_slot()
        slot.lock("BK-001", 10)
        result = slot.confirm("BK-002")
        assert result is False
        assert slot.status == SlotStatus.LOCKED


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
    
    def test_overlapping_slots(self):
        start1 = datetime.now() + timedelta(days=1)
        end1 = start1 + timedelta(hours=2)
        slot1 = TimeSlot(start1, end1)
        
        start2 = start1 + timedelta(hours=1)
        end2 = start2 + timedelta(hours=2)
        slot2 = TimeSlot(start2, end2)
        
        assert slot1.overlaps_with(slot2) is True