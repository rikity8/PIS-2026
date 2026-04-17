"""Command for creating a booking."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class CreateBookingCommand:
    """
    Команда для создания новой брони.
    Immutable DTO.
    """
    client_phone: str
    master_id: str
    service_id: str
    slot_time: datetime
    client_name: Optional[str] = None
    
    def __post_init__(self):
        """Валидация примитивов."""
        if not self.client_phone:
            raise ValueError("client_phone не может быть пустым")
        
        if not self.master_id:
            raise ValueError("master_id не может быть пустым")
        
        if not self.service_id:
            raise ValueError("service_id не может быть пустым")
        
        if self.slot_time < datetime.now():
            raise ValueError("slot_time не может быть в прошлом")