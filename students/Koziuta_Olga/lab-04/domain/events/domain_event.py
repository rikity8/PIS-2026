from abc import ABC, abstractmethod
from datetime import datetime


class DomainEvent(ABC):
    """Базовый интерфейс для всех доменных событий"""
    
    @abstractmethod
    def occurred_at(self) -> datetime:
        """Время наступления события"""
        pass
    
    @abstractmethod
    def event_name(self) -> str:
        """Название события"""
        pass