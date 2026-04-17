"""Handler for GetBookingQuery."""

from ..get_booking_query import GetBookingQuery


class GetBookingHandler:
    """
    Обработчик запроса получения брони.
    Только чтение данных, без изменений состояния.
    """
    
    def __init__(self, booking_repository):
        """
        Args:
            booking_repository: BookingRepository порт
        """
        self._booking_repo = booking_repository
    
    def handle(self, query: GetBookingQuery) -> dict:
        """
        Возвращает бронь по ID в виде DTO.
        
        Returns:
            dict: DTO брони или None
        """
        booking = self._booking_repo.find_by_id(query.booking_id)
        
        if not booking:
            return None
        
        # Преобразуем доменную модель в DTO
        return {
            "id": booking.id,
            "client_phone": booking.client_phone,
            "master_id": booking.master_id,
            "service_id": booking._service_id,
            "slot_time": booking.slot_time.isoformat(),
            "status": booking.status.value,
            "created_at": booking.created_at.isoformat()
        }