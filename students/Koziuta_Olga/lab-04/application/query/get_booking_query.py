"""Query for getting a booking."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GetBookingQuery:
    """
    Запрос на получение брони по ID.
    Query не изменяет состояние системы.
    """
    booking_id: str
    
    def __post_init__(self):
        if not self.booking_id:
            raise ValueError("booking_id не может быть пустым")