"""Domain entity: Slot (Временной слот)."""

from datetime import datetime
from typing import Optional


class SlotStatus(str):
    """Статусы временного слота."""
    FREE = "free"
    LOCKED = "locked"
    BOOKED = "booked"


class Slot:
    """
    Доменная сущность: Временной слот мастера.
    """
    
    def __init__(
        self,
        slot_id: str,
        master_id: str,
        start_time: datetime,
        end_time: datetime
    ):
        self.id = slot_id
        self.master_id = master_id
        self.start_time = start_time
        self.end_time = end_time
        self.status = SlotStatus.FREE
        self.locked_by: Optional[str] = None
        self.locked_until: Optional[datetime] = None
        self.booking_id: Optional[str] = None
    
    def is_free(self) -> bool:
        """Проверяет, свободен ли слот."""
        if self.status == SlotStatus.FREE:
            return True
        if self.status == SlotStatus.LOCKED and self.locked_until:
            if datetime.now() > self.locked_until:
                self.status = SlotStatus.FREE
                self.locked_by = None
                self.locked_until = None
                return True
        return False
    
    def lock(self, booking_id: str, ttl_minutes: int = 10) -> bool:
        """
        Блокирует слот на указанное время.
        
        Returns:
            True если удалось заблокировать
        """
        if not self.is_free():
            return False
        
        self.status = SlotStatus.LOCKED
        self.locked_by = booking_id
        self.locked_until = datetime.now().replace(
            second=0, microsecond=0
        )  
        return True
    
    def unlock(self) -> bool:
        """Освобождает слот."""
        if self.status == SlotStatus.LOCKED:
            self.status = SlotStatus.FREE
            self.locked_by = None
            self.locked_until = None
            return True
        return False
    
    def confirm(self, booking_id: str) -> bool:
        """Окончательно подтверждает бронирование слота."""
        if self.status == SlotStatus.LOCKED and self.locked_by == booking_id:
            self.status = SlotStatus.BOOKED
            self.booking_id = booking_id
            return True
        return False