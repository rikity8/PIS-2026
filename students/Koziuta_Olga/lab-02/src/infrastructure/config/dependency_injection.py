"""Dependency Injection container configuration."""

from src.application.service.booking_service import BookingService
from src.infrastructure.adapter.out.in_memory_booking_repository import InMemoryBookingRepository
from src.infrastructure.adapter.out.console_notification_service import ConsoleNotificationService


class DependencyContainer:
    """
    Конфигурация DI: связывание портов (интерфейсов) с адаптерами (реализациями).
    
    Принцип: сервис не создаёт зависимости сам — они передаются через конструктор.
    """
    
    def __init__(self, use_mock: bool = True):
        """
        Инициализирует контейнер зависимостей.
        
        Args:
            use_mock: Использовать mock-реализации (True) или реальные (False)
        """
        # 1. Создаём исходящие адаптеры (реализации портов)
        self.booking_repository = InMemoryBookingRepository()
        
        # TODO: добавить SlotRepository (аналогично)
        self.slot_repository = None  # InMemorySlotRepository() в Lab #4
        
        # 2. Создаём сервис уведомлений
        self.notification_service = ConsoleNotificationService()
        
        # 3. Создаём application service с инжекцией зависимостей
        self.booking_service = BookingService(
            booking_repository=self.booking_repository,
            slot_repository=self.slot_repository,
            notification_service=self.notification_service
        )
    
    def get_booking_service(self) -> BookingService:
        """Возвращает экземпляр сервиса бронирования."""
        return self.booking_service
    
    def get_booking_repository(self):
        """Возвращает репозиторий (для тестов)."""
        return self.booking_repository
    
    def get_notification_service(self):
        """Возвращает сервис уведомлений."""
        return self.notification_service


# Пример использования
def setup_demo():
    """Демонстрация работы DI контейнера."""
    container = DependencyContainer(use_mock=True)
    service = container.get_booking_service()
    print("DI Container готов к работе!")
    print(f"   Booking Service: {service}")
    return container