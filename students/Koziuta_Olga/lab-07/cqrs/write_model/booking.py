"""Write Model: Booking aggregate with invariants."""

from datetime import datetime, timedelta
from typing import Optional, List
from enum import Enum


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    COMPLETED = "completed"


class DomainEvent:
    """Базовый класс для доменных событий."""
    def __init__(self, occurred_at: datetime = None):
        self.occurred_at = occurred_at or datetime.now()


class BookingCreatedEvent(DomainEvent):
    def __init__(self, booking_id: str, client_phone: str, master_id: str, 
                 service_id: str, slot_time: datetime):
        super().__init__()
        self.booking_id = booking_id
        self.client_phone = client_phone
        self.master_id = master_id
        self.service_id = service_id
        self.slot_time = slot_time
    
    def event_name(self) -> str:
        return "booking.created"


class BookingConfirmedEvent(DomainEvent):
    def __init__(self, booking_id: str, confirmed_at: datetime):
        super().__init__()
        self.booking_id = booking_id
        self.confirmed_at = confirmed_at
    
    def event_name(self) -> str:
        return "booking.confirmed"


class BookingCancelledEvent(DomainEvent):
    def __init__(self, booking_id: str, reason: str, cancelled_at: datetime):
        super().__init__()
        self.booking_id = booking_id
        self.reason = reason
        self.cancelled_at = cancelled_at
    
    def event_name(self) -> str:
        return "booking.cancelled"


class Booking:
    """
    Write Model: Агрегат Booking.
    Отвечает за бизнес-правила и инварианты.
    """
    
    CONFIRMATION_TTL_MINUTES = 10
    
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
        self._events: List[DomainEvent] = []
        
        # Регистрируем событие создания
        self._register_event(BookingCreatedEvent(
            booking_id=self._id,
            client_phone=self._client_phone,
            master_id=self._master_id,
            service_id=self._service_id,
            slot_time=self._slot_time
        ))
    
    def set_confirmation_code(self, code: str) -> None:
        """Установить код подтверждения."""
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Нельзя установить код для брони в статусе {self._status}")
        self._confirmation_code = code
    
    def confirm(self, code: str) -> None:
        """Подтвердить бронь по SMS-коду."""
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Бронь должна быть в статусе PENDING")
        
        elapsed = (datetime.now() - self._created_at).total_seconds() / 60
        if elapsed > self.CONFIRMATION_TTL_MINUTES:
            self._status = BookingStatus.EXPIRED
            raise ValueError("Бронь просрочена")
        
        if self._confirmation_code != code:
            raise ValueError("Неверный код подтверждения")
        
        self._status = BookingStatus.CONFIRMED
        self._confirmed_at = datetime.now()
        
        self._register_event(BookingConfirmedEvent(
            booking_id=self._id,
            confirmed_at=self._confirmed_at
        ))
    
    def cancel(self, reason: str) -> None:
        """Отменить бронь."""
        if self._status == BookingStatus.COMPLETED:
            raise ValueError("Нельзя отменить завершённую бронь")
        
        if self._status == BookingStatus.CANCELLED:
            raise ValueError("Бронь уже отменена")
        
        if self._status == BookingStatus.CONFIRMED:
            time_until_start = (self._slot_time - datetime.now()).total_seconds() / 3600
            if time_until_start < 1:
                raise ValueError("Нельзя отменить бронь менее чем за час до начала")
        
        self._status = BookingStatus.CANCELLED
        self._cancelled_at = datetime.now()
        self._cancelled_reason = reason
        
        self._register_event(BookingCancelledEvent(
            booking_id=self._id,
            reason=reason,
            cancelled_at=self._cancelled_at
        ))
    
    def complete(self) -> None:
        """Отметить бронь как выполненную."""
        if self._status != BookingStatus.CONFIRMED:
            raise ValueError(f"Нельзя завершить бронь в статусе {self._status}")
        self._status = BookingStatus.COMPLETED
    
    def is_active(self) -> bool:
        return self._status in [BookingStatus.PENDING, BookingStatus.CONFIRMED]
    
    def _register_event(self, event: DomainEvent) -> None:
        self._events.append(event)
    
    def get_events(self) -> List[DomainEvent]:
        return self._events.copy()
    
    def clear_events(self) -> None:
        self._events.clear()
    
    # Геттеры для Read Model
    @property
    def id(self) -> str:
        return self._id
    
    @property
    def client_phone(self) -> str:
        return self._client_phone
    
    @property
    def client_name(self) -> Optional[str]:
        return self._client_name
    
    @property
    def master_id(self) -> str:
        return self._master_id
    
    @property
    def service_id(self) -> str:
        return self._service_id
    
    @property
    def slot_time(self) -> datetime:
        return self._slot_time
    
    @property
    def status(self) -> BookingStatus:
        return self._status
    
    @property
    def created_at(self) -> datetime:
        return self._created_at
    
    @property
    def confirmed_at(self) -> Optional[datetime]:
        return self._confirmed_at
    
    @property
    def cancelled_at(self) -> Optional[datetime]:
        return self._cancelled_at
    
    @property
    def cancelled_reason(self) -> Optional[str]:
        return self._cancelled_reason