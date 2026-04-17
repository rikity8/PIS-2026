"""Handler for CreateBookingCommand."""

import uuid
import random
from datetime import datetime

from ..create_booking_command import CreateBookingCommand
from ....domain.models.booking import Booking


class CreateBookingHandler:
    """
    Обработчик команды создания брони.
    
    Шаги:
    1. Валидация входных данных
    2. Создание агрегата
    3. Вызов методов агрегата
    4. Сохранение через Repository
    5. Отправка уведомлений
    """
    
    def __init__(self, booking_repository, slot_repository, notification_service):
        """
        Args:
            booking_repository: BookingRepository порт
            slot_repository: SlotRepository порт
            notification_service: NotificationService порт
        """
        self._booking_repo = booking_repository
        self._slot_repo = slot_repository
        self._notification = notification_service
    
    def handle(self, command: CreateBookingCommand) -> str:
        """
        Создаёт новую бронь.
        
        Returns:
            booking_id: ID созданной брони
        """
        # 1. Проверяем доступность слота
        free_slots = self._slot_repo.find_free_slots(
            command.master_id,
            command.slot_time.date()
        )
        
        target_slot = None
        for slot in free_slots:
            if slot.start_time == command.slot_time:
                target_slot = slot
                break
        
        if not target_slot:
            raise ValueError(f"Слот {command.slot_time} не доступен")
        
        # 2. Создаём бронь (доменная сущность)
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        booking = Booking(
            booking_id=booking_id,
            client_phone=command.client_phone,
            master_id=command.master_id,
            service_id=command.service_id,
            slot_time=command.slot_time,
            client_name=command.client_name
        )
        
        # 3. Генерируем код подтверждения (6 цифр)
        confirmation_code = f"{random.randint(0, 999999):06d}"
        booking.set_confirmation_code(confirmation_code)
        
        # 4. Блокируем слот
        locked = self._slot_repo.lock_slot(target_slot.id, booking_id, ttl_minutes=10)
        if not locked:
            raise ValueError(f"Не удалось заблокировать слот {command.slot_time}")
        
        # 5. Сохраняем бронь
        self._booking_repo.save(booking)
        
        # 6. Отправляем SMS с кодом
        self._notification.send_confirmation_code(
            command.client_phone,
            confirmation_code,
            booking_id
        )
        
        # 7. Возвращаем ID
        return booking_id