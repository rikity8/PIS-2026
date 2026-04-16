from datetime import datetime
from .domain_event import DomainEvent


class BookingConfirmedEvent(DomainEvent):
    """Событие: бронь подтверждена"""
    
    def __init__(self, booking_id: str, client_phone: str, 
                 master_id: str, slot_time: datetime):
        self._booking_id = booking_id
        self._client_phone = client_phone
        self._master_id = master_id
        self._slot_time = slot_time
        self._occurred_at = datetime.now()
    
    @property
    def booking_id(self) -> str:
        return self._booking_id
    
    @property
    def client_phone(self) -> str:
        return self._client_phone
    
    @property
    def master_id(self) -> str:
        return self._master_id
    
    @property
    def slot_time(self) -> datetime:
        return self._slot_time
    
    def occurred_at(self) -> datetime:
        return self._occurred_at
    
    def event_name(self) -> str:
        return "booking.confirmed"