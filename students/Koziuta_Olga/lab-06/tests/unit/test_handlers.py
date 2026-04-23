"""Юнит-тесты для Application Layer (handlers)."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock
from dataclasses import dataclass
from typing import Optional
import uuid
import random


# ========== Command ==========

@dataclass(frozen=True)
class CreateBookingCommand:
    client_phone: str
    master_id: str
    service_id: str
    slot_time: datetime
    client_name: Optional[str] = None
    
    def __post_init__(self):
        if not self.client_phone:
            raise ValueError("client_phone не может быть пустым")
        if not self.master_id:
            raise ValueError("master_id не может быть пустым")
        if self.slot_time < datetime.now():
            raise ValueError("slot_time не может быть в прошлом")


# ========== Domain Models ==========

class Booking:
    def __init__(self, booking_id: str, client_phone: str, master_id: str,
                 service_id: str, slot_time: datetime, client_name: str = None):
        self.id = booking_id
        self.client_phone = client_phone
        self._master_id = master_id
        self._service_id = service_id
        self.slot_time = slot_time
        self._confirmation_code = None
        self.status = "pending"
    
    def set_confirmation_code(self, code: str):
        self._confirmation_code = code


# ========== Handler ==========

class CreateBookingHandler:
    def __init__(self, booking_repository, slot_repository, notification_service):
        self._booking_repo = booking_repository
        self._slot_repo = slot_repository
        self._notification = notification_service
    
    def handle(self, command: CreateBookingCommand) -> str:
        # Проверяем доступность слота
        free_slots = self._slot_repo.find_free_slots(
            command.master_id, command.slot_time.date()
        )
        
        target_slot = None
        for slot in free_slots:
            if slot.start_time == command.slot_time:
                target_slot = slot
                break
        
        if not target_slot:
            raise ValueError(f"Слот {command.slot_time} не доступен")
        
        # Создаём бронь
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        booking = Booking(
            booking_id, command.client_phone, command.master_id,
            command.service_id, command.slot_time, command.client_name
        )
        
        confirmation_code = f"{random.randint(0, 999999):06d}"
        booking.set_confirmation_code(confirmation_code)
        
        # Блокируем слот
        locked = self._slot_repo.lock_slot(target_slot.id, booking_id, 10)
        if not locked:
            raise ValueError(f"Не удалось заблокировать слот")
        
        self._booking_repo.save(booking)
        self._notification.send_confirmation_code(command.client_phone, confirmation_code, booking_id)
        
        return booking_id


# ========== Тесты ==========

class TestCreateBookingHandler:
    
    def setup_method(self):
        self.mock_booking_repo = Mock()
        self.mock_slot_repo = Mock()
        self.mock_notification = Mock()
        
        self.handler = CreateBookingHandler(
            self.mock_booking_repo,
            self.mock_slot_repo,
            self.mock_notification
        )
    
    def create_mock_slot(self):
        mock_slot = Mock()
        mock_slot.id = "SL-001"
        mock_slot.start_time = datetime.now() + timedelta(days=1)
        return mock_slot
    
    def test_create_booking_success(self):
        mock_slot = self.create_mock_slot()
        self.mock_slot_repo.find_free_slots.return_value = [mock_slot]
        self.mock_slot_repo.lock_slot.return_value = True
        
        command = CreateBookingCommand(
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1)
        )
        
        booking_id = self.handler.handle(command)
        
        assert booking_id.startswith("BK-")
        assert self.mock_booking_repo.save.called
        assert self.mock_notification.send_confirmation_code.called
    
    def test_create_booking_slot_not_available(self):
        self.mock_slot_repo.find_free_slots.return_value = []
        
        command = CreateBookingCommand(
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1)
        )
        
        with pytest.raises(ValueError, match="не доступен"):
            self.handler.handle(command)
    
    def test_create_booking_slot_lock_failed(self):
        mock_slot = self.create_mock_slot()
        self.mock_slot_repo.find_free_slots.return_value = [mock_slot]
        self.mock_slot_repo.lock_slot.return_value = False
        
        command = CreateBookingCommand(
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1)
        )
        
        with pytest.raises(ValueError, match="Не удалось заблокировать"):
            self.handler.handle(command)
    
    def test_create_booking_invalid_phone(self):
        with pytest.raises(ValueError):
            CreateBookingCommand(
                client_phone="",
                master_id="M-001",
                service_id="S-001",
                slot_time=datetime.now() + timedelta(days=1)
            )
    
    def test_create_booking_past_slot_time(self):
        with pytest.raises(ValueError, match="не может быть в прошлом"):
            CreateBookingCommand(
                client_phone="+375291234567",
                master_id="M-001",
                service_id="S-001",
                slot_time=datetime.now() - timedelta(days=1)
            )