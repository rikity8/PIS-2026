"""Projection: Synchronizes Read Model using Domain Events."""

from typing import Type, Dict, Any
from datetime import datetime

from ..write_model.booking import (
    Booking, BookingCreatedEvent, BookingConfirmedEvent, 
    BookingCancelledEvent, DomainEvent
)
from ..read_model.booking_view import BookingView, BookingViewRepository


class BookingProjection:
    """
    Проекция: обновляет Read Model на основе доменных событий.
    Event-Driven синхронизация между Write и Read моделями.
    """
    
    def __init__(self, view_repository: BookingViewRepository):
        self._view_repo = view_repository
        self._handlers: Dict[Type[DomainEvent], callable] = {
            BookingCreatedEvent: self._on_booking_created,
            BookingConfirmedEvent: self._on_booking_confirmed,
            BookingCancelledEvent: self._on_booking_cancelled,
        }
    
    def process_event(self, event: DomainEvent) -> None:
        """Обрабатывает доменное событие и обновляет Read Model."""
        handler = self._handlers.get(type(event))
        if handler:
            handler(event)
    
    def process_events(self, events: list[DomainEvent]) -> None:
        """Обрабатывает несколько событий."""
        for event in events:
            self.process_event(event)
    
    def rebuild_from_booking(self, booking: Booking) -> None:
        """Перестраивает Read Model из агрегата (для миграций)."""
        view = self._create_view_from_booking(booking)
        self._view_repo.save(view)
    
    def _on_booking_created(self, event: BookingCreatedEvent) -> None:
        """Обработчик события создания брони."""
        # Создаём Read Model из события
        view = BookingView(
            id=event.booking_id,
            client_phone=event.client_phone,
            client_name=None,
            master_id=event.master_id,
            master_name=None,  # Будет денормализовано из Master в будущем
            service_id=event.service_id,
            service_name=None,  # Будет денормализовано из Service в будущем
            slot_time=event.slot_time,
            slot_end_time=event.slot_time,  # + duration
            status="pending",
            created_at=event.occurred_at,
            confirmed_at=None,
            cancelled_at=None,
            cancelled_reason=None
        )
        self._view_repo.save(view)
        print(f"[PROJECTION] Created view for booking {event.booking_id}")
    
    def _on_booking_confirmed(self, event: BookingConfirmedEvent) -> None:
        """Обработчик события подтверждения брони."""
        view = self._view_repo.find_by_id(event.booking_id)
        if view:
            view.status = "confirmed"
            view.confirmed_at = event.confirmed_at
            self._view_repo.save(view)
            print(f"[PROJECTION] Updated view for booking {event.booking_id} -> confirmed")
    
    def _on_booking_cancelled(self, event: BookingCancelledEvent) -> None:
        """Обработчик события отмены брони."""
        view = self._view_repo.find_by_id(event.booking_id)
        if view:
            view.status = "cancelled"
            view.cancelled_at = event.cancelled_at
            view.cancelled_reason = event.reason
            self._view_repo.save(view)
            print(f"[PROJECTION] Updated view for booking {event.booking_id} -> cancelled")
    
    def _create_view_from_booking(self, booking: Booking) -> BookingView:
        """Создаёт Read Model из агрегата."""
        return BookingView(
            id=booking.id,
            client_phone=booking.client_phone,
            client_name=booking.client_name,
            master_id=booking.master_id,
            service_id=booking.service_id,
            slot_time=booking.slot_time,
            status=booking.status.value,
            created_at=booking.created_at,
            confirmed_at=booking.confirmed_at,
            cancelled_at=booking.cancelled_at,
            cancelled_reason=booking.cancelled_reason
        )


class BookingServiceWithProjection:
    """
    Сервис, который синхронизирует Write и Read модели.
    """
    
    def __init__(self, booking_repository, projection: BookingProjection):
        self._booking_repo = booking_repository
        self._projection = projection
    
    def save_booking(self, booking: Booking) -> None:
        """Сохраняет агрегат и обновляет проекцию."""
        # Сохраняем Write Model
        self._booking_repo.save(booking)
        
        # Обновляем Read Model через проекцию
        events = booking.get_events()
        self._projection.process_events(events)
        booking.clear_events()
    
    def get_booking_view(self, booking_id: str) -> BookingView:
        """Получает Read Model (быстрый запрос)."""
        return self._projection._view_repo.find_by_id(booking_id)