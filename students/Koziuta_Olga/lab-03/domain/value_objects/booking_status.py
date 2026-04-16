from enum import Enum


class BookingStatus(str, Enum):
    """Value Object: Статус брони"""
    
    PENDING = "pending"      # Ожидает подтверждения
    CONFIRMED = "confirmed"  # Подтверждена
    CANCELLED = "cancelled"  # Отменена
    EXPIRED = "expired"      # Просрочена
    COMPLETED = "completed"  # Выполнена
    
    def can_be_confirmed(self) -> bool:
        """Может ли быть подтверждена"""
        return self == BookingStatus.PENDING
    
    def can_be_cancelled(self) -> bool:
        """Может ли быть отменена"""
        return self in [BookingStatus.PENDING, BookingStatus.CONFIRMED]
    
    def is_active(self) -> bool:
        """Активна ли бронь"""
        return self in [BookingStatus.PENDING, BookingStatus.CONFIRMED]