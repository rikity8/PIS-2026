from datetime import datetime, timedelta
from typing import Optional, List
from ..value_objects import BookingStatus, PhoneNumber, TimeSlot
from ..events import BookingConfirmedEvent, DomainEvent
from ..exceptions import DomainException  
class Booking:
    """Entity: Бронь (Aggregate Root)"""
    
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
    
    # ============ Бизнес-методы ============
    
    def set_confirmation_code(self, code: str) -> None:
        """Установить код подтверждения"""
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Нельзя установить код для брони в статусе {self._status}")
        self._confirmation_code = code
    
    def confirm(self, code: str) -> None:
        """Подтвердить бронь по SMS-коду"""
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Бронь должна быть в статусе PENDING, текущий: {self._status}")
        
        # Инвариант: проверка времени жизни
        elapsed = (datetime.now() - self._created_at).total_seconds() / 60
        if elapsed > self.CONFIRMATION_TTL_MINUTES:
            self._status = BookingStatus.EXPIRED
            raise DomainException(
                f"Бронь просрочена. Прошло {elapsed:.1f} минут",
                code="BOOKING_EXPIRED"
            )
        
        # Инвариант: проверка кода
        if self._confirmation_code != code:
            raise DomainException(f"Неверный код подтверждения: {code}", code="INVALID_CODE")
        
        self._status = BookingStatus.CONFIRMED
        self._confirmed_at = datetime.now()
        
        # Доменное событие
        self._register_event(BookingConfirmedEvent(
            booking_id=self._id,
            client_phone=self._client_phone,
            master_id=self._master_id,
            slot_time=self._slot_time
        ))
    
    def cancel(self, reason: str) -> None:
        """Отменить бронь"""
        if self._status == BookingStatus.COMPLETED:
            raise DomainException("Нельзя отменить завершённую бронь", code="CANCELL_NOT_ALLOWED")
        
        if self._status == BookingStatus.CANCELLED:
            raise DomainException("Бронь уже отменена", code="ALREADY_CANCELLED")
        
        # Инвариант: нельзя отменить за час до начала
        if self._status == BookingStatus.CONFIRMED:
            time_until_start = (self._slot_time - datetime.now()).total_seconds() / 3600
            if time_until_start < 1:
                raise DomainException(
                    f"Нельзя отменить бронь менее чем за час до начала",
                    code="CANCELL_TOO_LATE"
                )
        
        self._status = BookingStatus.CANCELLED
        self._cancelled_at = datetime.now()
        self._cancelled_reason = reason
    
    def complete(self) -> None:
        """Отметить бронь как выполненную"""
        if self._status != BookingStatus.CONFIRMED:
            raise DomainException(
                f"Нельзя завершить бронь в статусе {self._status}",
                code="COMPLETE_NOT_ALLOWED"
            )
        self._status = BookingStatus.COMPLETED
    
    def is_active(self) -> bool:
        """Активна ли бронь"""
        return self._status.is_active()
    
    # ============ События ============
    
    def _register_event(self, event: DomainEvent) -> None:
        self._events.append(event)
    
    @property
    def events(self) -> List[DomainEvent]:
        return self._events.copy()
    
    def clear_events(self) -> None:
        self._events.clear()
    
    # ============ Геттеры ============
    
    @property
    def id(self) -> str:
        return self._id
    
    @property
    def client_phone(self) -> str:
        return self._client_phone
    
    @property
    def master_id(self) -> str:
        return self._master_id
    
    @property
    def slot_time(self) -> datetime:
        return self._slot_time
    
    @property
    def status(self) -> BookingStatus:
        return self._status
    
    @property
    def created_at(self) -> datetime:
        return self._created_at
    
    # ============ Равенство по ID ============
    
    def __eq__(self, other) -> bool:
        if not isinstance(other, Booking):
            return False
        return self._id == other._id
    
    def __hash__(self) -> int:
        return hash(self._id)