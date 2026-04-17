"""Domain entity: Slot (Временной слот)."""

from datetime import datetime, timedelta
from typing import Optional


class SlotStatus:
    """Статусы временного слота."""
    FREE = "free"
    LOCKED = "locked"
    BOOKED = "booked"


class Slot:
    """
    Доменная сущность: Временной слот мастера.
    """
    
    def __init__(self, slot_id: str, master_id: str, start_time: datetime, end_time: datetime):
        self.id = slot_id
        self.master_id = master_id
        self.start_time = start_time
        self.end_time = end_time
        self._status = SlotStatus.FREE
        self._locked_by: Optional[str] = None
        self._locked_until: Optional[datetime] = None
        self._booking_id: Optional[str] = None
    
    @property
    def status(self) -> str:
        return self._status
    
    def is_free(self) -> bool:
        """Проверяет, свободен ли слот."""
        if self._status == SlotStatus.FREE:
            return True
        if self._status == SlotStatus.LOCKED and self._locked_until:
            if datetime.now() > self._locked_until:
                self._status = SlotStatus.FREE
                self._locked_by = None
                self._locked_until = None
                return True
        return False
    
    def lock(self, booking_id: str, ttl_minutes: int = 10) -> bool:
        """Блокирует слот на указанное время."""
        if not self.is_free():
            return False
        self._status = SlotStatus.LOCKED
        self._locked_by = booking_id
        self._locked_until = datetime.now() + timedelta(minutes=ttl_minutes)
        return True
    
    def unlock(self) -> bool:
        """Освобождает слот."""
        if self._status == SlotStatus.LOCKED:
            self._status = SlotStatus.FREE
            self._locked_by = None
            self._locked_until = None
            return True
        return False
    
    def confirm(self, booking_id: str) -> bool:
        """Окончательно подтверждает бронирование слота."""
        if self._status == SlotStatus.LOCKED and self._locked_by == booking_id:
            self._status = SlotStatus.BOOKED
            self._booking_id = booking_id
            return True
        return False
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Slot):
            return False
        return self.id == other.id
    
    def __hash__(self) -> int:
        return hash(self.id)