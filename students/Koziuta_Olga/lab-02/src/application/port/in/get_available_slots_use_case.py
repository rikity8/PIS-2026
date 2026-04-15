"""Inbound port: Get available slots use case."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import List, Dict, Any


@dataclass
class GetAvailableSlotsQuery:
    """
    DTO для запроса доступных слотов.
    """
    master_id: str
    date: date


class GetAvailableSlotsUseCase(ABC):
    """
    Входящий порт: получение доступных слотов мастера.
    """
    
    @abstractmethod
    def get_available_slots(self, query: GetAvailableSlotsQuery) -> List[Dict[str, Any]]:
        """
        Возвращает список свободных слотов мастера на указанную дату.
        
        Args:
            query: Параметры запроса (мастер, дата)
            
        Returns:
            List[Dict]: Список свободных слотов с временем
        """
        pass