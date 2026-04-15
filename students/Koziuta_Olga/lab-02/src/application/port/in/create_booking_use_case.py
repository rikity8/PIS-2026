"""Inbound port: Create booking use case."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class CreateBookingCommand:
    """
    DTO для команды создания брони.
    """
    client_phone: str
    master_id: str
    service_id: str
    slot_time: datetime
    client_name: Optional[str] = None


class CreateBookingUseCase(ABC):
    """
    Входящий порт: создание брони.
    Вызывается из REST контроллера при записи клиента.
    """
    
    @abstractmethod
    def create_booking(self, command: CreateBookingCommand) -> str:
        """
        Создаёт бронь в статусе PENDING и резервирует слот.
        
        Args:
            command: Данные для создания брони
            
        Returns:
            booking_id: Уникальный идентификатор брони
            
        Raises:
            SlotAlreadyBookedException: Если слот уже занят
            MasterNotFoundException: Если мастер не найден
        """
        pass