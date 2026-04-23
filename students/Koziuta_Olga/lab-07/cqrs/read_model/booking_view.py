"""Read Model: Denormalized Booking View for fast queries."""

from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass, field


@dataclass
class BookingView:
    """
    Read Model: Денормализованное представление брони.
    Оптимизировано для чтения (низкая задержка, сложные запросы).
    """
    id: str
    client_phone: str
    client_name: Optional[str]
    master_id: str
    master_name: Optional[str] = None      # Денормализовано из Master
    service_id: str
    service_name: Optional[str] = None     # Денормализовано из Service
    service_duration_minutes: Optional[int] = None
    slot_time: datetime
    slot_end_time: Optional[datetime] = None
    status: str
    created_at: datetime
    confirmed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    cancelled_reason: Optional[str] = None
    can_be_cancelled: bool = True          # Вычисляемое поле
    time_until_start_hours: Optional[float] = None  # Вычисляемое поле
    
    def __post_init__(self):
        """Вычисление производных полей."""
        now = datetime.now()
        if self.slot_time > now:
            self.time_until_start_hours = (self.slot_time - now).total_seconds() / 3600
            self.can_be_cancelled = self.status == "confirmed" and self.time_until_start_hours >= 1
        else:
            self.can_be_cancelled = False
    
    def to_dict(self) -> dict:
        """Сериализация для JSON ответа."""
        return {
            "id": self.id,
            "client_phone": self.client_phone,
            "client_name": self.client_name,
            "master_id": self.master_id,
            "master_name": self.master_name,
            "service_id": self.service_id,
            "service_name": self.service_name,
            "slot_time": self.slot_time.isoformat(),
            "slot_end_time": self.slot_end_time.isoformat() if self.slot_end_time else None,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "confirmed_at": self.confirmed_at.isoformat() if self.confirmed_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "cancelled_reason": self.cancelled_reason,
            "can_be_cancelled": self.can_be_cancelled,
            "time_until_start_hours": self.time_until_start_hours
        }


class BookingViewRepository:
    """
    Read Model Repository.
    Работает только с денормализованными данными.
    """
    
    def __init__(self):
        self._views: dict[str, BookingView] = {}
    
    def save(self, view: BookingView) -> None:
        """Сохраняет или обновляет Read Model."""
        self._views[view.id] = view
    
    def find_by_id(self, booking_id: str) -> Optional[BookingView]:
        """Находит по ID."""
        return self._views.get(booking_id)
    
    def find_by_client_phone(self, phone: str, limit: int = 10) -> List[BookingView]:
        """Находит все брони клиента."""
        result = []
        for view in self._views.values():
            if view.client_phone == phone:
                result.append(view)
                if len(result) >= limit:
                    break
        return result
    
    def find_active(self, limit: int = 50) -> List[BookingView]:
        """Находит активные брони (pending или confirmed)."""
        result = []
        for view in self._views.values():
            if view.status in ["pending", "confirmed"]:
                result.append(view)
                if len(result) >= limit:
                    break
        return result
    
    def delete(self, booking_id: str) -> bool:
        """Удаляет Read Model."""
        if booking_id in self._views:
            del self._views[booking_id]
            return True
        return False
    
    def get_all(self) -> List[BookingView]:
        """Возвращает все Read Model."""
        return list(self._views.values())