from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class TimeSlot:
    """Value Object: Временной интервал"""
    
    start_time: datetime
    end_time: datetime
    
    def __post_init__(self):
        """Валидация при создании"""
        if self.start_time < datetime.now():
            raise ValueError("Время начала не может быть в прошлом")
        
        if self.end_time <= self.start_time:
            raise ValueError("Время окончания должно быть позже времени начала")
        
        duration = (self.end_time - self.start_time).total_seconds() / 3600
        if duration > 4:
            raise ValueError(f"Длительность не может превышать 4 часа: {duration}ч")
        
        if duration < 0.25:
            raise ValueError(f"Длительность не может быть менее 15 минут: {duration}ч")
    
    def duration_minutes(self) -> int:
        """Длительность в минутах"""
        return int((self.end_time - self.start_time).total_seconds() / 60)
    
    def overlaps_with(self, other: 'TimeSlot') -> bool:
        """Проверяет пересечение с другим интервалом"""
        return (self.start_time < other.end_time and 
                self.end_time > other.start_time)