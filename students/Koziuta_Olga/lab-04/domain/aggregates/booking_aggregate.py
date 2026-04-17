from typing import Optional, List
from ..models import Booking
from ..value_objects import PhoneNumber, TimeSlot, BookingStatus
from ..events import DomainEvent


class BookingAggregate:
    """Агрегат брони (корень агрегации)"""
    
    def __init__(self, booking: Booking):
        self._booking = booking
    
    @property
    def booking(self) -> Booking:
        return self._booking
    
    @property
    def id(self) -> str:
        return self._booking.id
    
    @property
    def status(self) -> BookingStatus:
        return self._booking.status
    
    def confirm(self, code: str) -> None:
        """Подтвердить бронь"""
        self._booking.confirm(code)
    
    def cancel(self, reason: str) -> None:
        """Отменить бронь"""
        self._booking.cancel(reason)
    
    def complete(self) -> None:
        """Завершить бронь"""
        self._booking.complete()
    
    def get_events(self) -> List[DomainEvent]:
        """Получить доменные события"""
        return self._booking.events
    
    def clear_events(self) -> None:
        """Очистить события"""
        self._booking.clear_events()