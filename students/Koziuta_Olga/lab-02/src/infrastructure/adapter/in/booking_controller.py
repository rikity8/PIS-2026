"""REST controller for booking endpoints."""

from typing import List, Dict, Any


class BookingController:
    """
    Входящий REST адаптер.
    Обрабатывает HTTP запросы и преобразует их в вызовы use-case'ов.
    """
    
    def __init__(self, booking_service):
        """
        Args:
            booking_service: реализация CreateBookingUseCase и др.
        """
        self.booking_service = booking_service
    
    def create_booking_endpoint(self, request_data: dict) -> dict:
        """
        POST /api/bookings
        Создаёт новую бронь.
        
        Request body:
        {
            "client_phone": "+375291234567",
            "master_id": "master_001",
            "service_id": "service_001",
            "slot_time": "2026-04-15T14:00:00",
            "client_name": "Olga"
        }
        
        Response:
        {
            "booking_id": "bk_12345",
            "status": "pending",
            "message": "SMS with code sent"
        }
        """
        try:
            # Преобразуем request в Command DTO
            # TODO: реализовать в Lab #4
            
            # booking_id = self.booking_service.create_booking(command)
            
            return {
                "success": True,
                "message": "Booking created, waiting for confirmation",
                "booking_id": "temp_id"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def cancel_booking_endpoint(self, booking_id: str, request_data: dict) -> dict:
        """
        DELETE /api/bookings/{booking_id}
        Отменяет бронь.
        """
        try:
            # TODO: реализовать в Lab #4
            return {
                "success": True,
                "message": "Booking cancelled"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_available_slots_endpoint(self, master_id: str, date: str) -> List[Dict]:
        """
        GET /api/masters/{master_id}/slots?date=2026-04-15
        Возвращает доступные слоты мастера.
        """
        try:
            # TODO: реализовать в Lab #4
            return []
        except Exception as e:
            return []