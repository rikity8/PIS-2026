"""Domain entity: Booking (Бронь)."""

from datetime import datetime
from typing import Optional
from enum import Enum


class BookingStatus(str, Enum):
    """Статусы бронирования."""
    PENDING = "pending"      # Ожидает подтверждения
    CONFIRMED = "confirmed"  # Подтверждена
    CANCELLED = "cancelled"  # Отменена
    EXPIRED = "expired"      # Просрочена
    COMPLETED = "completed"  # Выполнена


class Booking:
    """
    Доменная сущность: Бронь.
    Содержит бизнес-логику изменения статусов.
    """
    
    def __init__(
        self,
        booking_id: str,
        client_phone: str,
        master_id: str,
        service_id: str,
        slot_time: datetime,
        client_name: Optional[str] = None
    ):
        self.id = booking_id
        self.client_phone = client_phone
        self.client_name = client_name
        self.master_id = master_id
        self.service_id = service_id
        self.slot_time = slot_time
        self.status = BookingStatus.PENDING
        self.created_at = datetime.now()
        self.confirmation_code: Optional[str] = None
        self.confirmed_at: Optional[datetime] = None
    
    def set_confirmation_code(self, code: str) -> None:
        """Устанавливает код подтверждения."""
        self.confirmation_code = code
    
    def confirm(self, code: str) -> bool:
        """
        Подтверждает бронь по коду.
        
        Args:
            code: Код подтверждения из SMS
            
        Returns:
            True если код верный и статус PENDING
            
        Raises:
            Exception: Если бронь просрочена или код неверный
        """
        # Проверка истечения времени (10 минут)
        elapsed = (datetime.now() - self.created_at).total_seconds()
        if elapsed > 600:
            self.status = BookingStatus.EXPIRED
            raise Exception("BookingExpiredException: Timeout 10 minutes")
        
        if self.status != BookingStatus.PENDING:
            return False
        
        if self.confirmation_code != code:
            raise Exception("InvalidCodeException: Wrong confirmation code")
        
        self.status = BookingStatus.CONFIRMED
        self.confirmed_at = datetime.now()
        return True
    
    def cancel(self, reason: str = "client_cancelled") -> None:
        """Отменяет бронь."""
        if self.status in [BookingStatus.COMPLETED, BookingStatus.CANCELLED]:
            return
        self.status = BookingStatus.CANCELLED
    
    def is_active(self) -> bool:
        """Проверяет, активна ли бронь."""
        return self.status in [BookingStatus.PENDING, BookingStatus.CONFIRMED]