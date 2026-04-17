"""Tests for CreateBookingHandler."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock

from application.command.create_booking_command import CreateBookingCommand
from application.command.handlers.create_booking_handler import CreateBookingHandler
from domain.models.booking import Booking
from domain.models.slot import Slot


class TestCreateBookingHandler:
    
    def setup_method(self):
        """Подготовка перед каждым тестом."""
        # Создаём моки
        self.mock_booking_repo = Mock()
        self.mock_slot_repo = Mock()
        self.mock_notification = Mock()
        
        # Создаём обработчик
        self.handler = CreateBookingHandler(
            self.mock_booking_repo,
            self.mock_slot_repo,
            self.mock_notification
        )
        
        # Создаём тестовый слот
        self.test_slot = Slot(
            slot_id="SL-001",
            master_id="M-001",
            start_time=datetime.now() + timedelta(days=1),
            end_time=datetime.now() + timedelta(days=1, hours=1)
        )
    
    def test_create_booking_success(self):
        """Тест успешного создания брони."""
        # Подготавливаем моки
        self.mock_slot_repo.find_free_slots.return_value = [self.test_slot]
        self.mock_slot_repo.lock_slot.return_value = True
        
        # Создаём команду
        command = CreateBookingCommand(
            client_phone="+375291234567",
            master_id="M-001",
            service_id="S-001",
            slot_time=datetime.now() + timedelta(days=1)
        )
        
        # Выполняем
        booking_id = self.handler.handle(command)
        
        # Проверяем
        assert booking_id.startswith("BK-")
        assert self.mock_booking_repo.save.called
        assert self.mock_notification.send_confirmation_code.called
    
    def test_create_booking_slot_not_available(self):
        """Тест: слот не доступен."""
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
        """Тест: не удалось заблокировать слот."""
        self.mock_slot_repo.find_free_slots.return_value = [self.test_slot]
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
        """Тест: неверный номер телефона."""
        with pytest.raises(ValueError):
            CreateBookingCommand(
                client_phone="",  # Пустой номер
                master_id="M-001",
                service_id="S-001",
                slot_time=datetime.now() + timedelta(days=1)
            )
    
    def test_create_booking_past_slot_time(self):
        """Тест: время слота в прошлом."""
        with pytest.raises(ValueError, match="не может быть в прошлом"):
            CreateBookingCommand(
                client_phone="+375291234567",
                master_id="M-001",
                service_id="S-001",
                slot_time=datetime.now() - timedelta(days=1)
            )