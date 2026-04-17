"""Application Service facade."""

from ..command.create_booking_command import CreateBookingCommand
from ..command.handlers.create_booking_handler import CreateBookingHandler
from ..query.get_booking_query import GetBookingQuery
from ..query.handlers.get_booking_handler import GetBookingHandler


class BookingService:
    """
    Application Service (Фасад).
    Делегирует вызовы Command и Query Handlers.
    """
    
    def __init__(
        self,
        create_handler: CreateBookingHandler,
        get_handler: GetBookingHandler
    ):
        self._create_handler = create_handler
        self._get_handler = get_handler
    
    def create_booking(self, command: CreateBookingCommand) -> str:
        """
        Команда: создание брони.
        Изменяет состояние системы.
        """
        return self._create_handler.handle(command)
    
    def get_booking(self, query: GetBookingQuery) -> dict:
        """
        Запрос: получение брони.
        Не изменяет состояние системы.
        """
        return self._get_handler.handle(query)