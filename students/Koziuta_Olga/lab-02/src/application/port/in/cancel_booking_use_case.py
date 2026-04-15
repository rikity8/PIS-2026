"""Inbound port: Cancel booking use case."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class CancelReason(Enum):
    """Причины отмены брони."""
    CLIENT_CANCELLED = "client_cancelled"
    MASTER_CANCELLED = "master_cancelled"
    TIMEOUT = "timeout"
    PAYMENT_FAILED = "payment_failed"


@dataclass
class CancelBookingCommand:
    """DTO для команды отмены брони."""
    booking_id: str
    reason: CancelReason
    cancelled_by: str  # "client", "master" или "system"


class CancelBookingUseCase(ABC):
    """
    Входящий порт: отмена брони.
    """
    
    @abstractmethod
    def cancel_booking(self, command: CancelBookingCommand) -> bool:
        """
        Отменяет бронь и освобождает слот.
        
        Args:
            command: ID брони, причина, кто отменил
            
        Returns:
            True если отменена успешно
        """
        pass