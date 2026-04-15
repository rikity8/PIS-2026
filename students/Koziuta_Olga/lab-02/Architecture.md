# Архитектура центрального сервиса: BookingService

## Диаграмма архитектуры (гексагональная)

```plantuml
@startuml
skinparam handwritten true
skinparam packageStyle rectangle

title BookingService - Hexagonal Architecture

package "Infrastructure Layer" {
    class BookingController <<Inbound Adapter>> {
        + create_booking(request)
        + cancel_booking(booking_id)
        + get_available_slots(master_id, date)
    }

    class InMemoryBookingRepository <<Outbound Adapter>> {
        + save(booking)
        + find_by_id(id)
        + find_by_client_phone(phone)
    }

    class ConsoleNotificationService <<Outbound Adapter>> {
        + send_confirmation_code(phone, code, booking_id)
        + send_booking_confirmed(client_id, details)
    }
}

package "Application Layer" {
    interface CreateBookingUseCase <<Inbound Port>> {
        + create_booking(command)
    }

    interface CancelBookingUseCase <<Inbound Port>> {
        + cancel_booking(command)
    }

    interface GetAvailableSlotsUseCase <<Inbound Port>> {
        + get_available_slots(query)
    }

    class BookingService <<Application Service>> {
        - booking_repository
        - slot_repository
        - notification_service
        + create_booking(command)
        + cancel_booking(command)
        + get_available_slots(query)
    }

    interface BookingRepository <<Outbound Port>> {
        + save(booking)
        + find_by_id(id): Booking
        + find_by_client_phone(phone): list
        + delete(booking_id): bool
    }

    interface SlotRepository <<Outbound Port>> {
        + lock_slot(slot_id, booking_id, ttl)
        + unlock_slot(slot_id)
        + find_free_slots(master_id, date): list
    }

    interface NotificationService <<Outbound Port>> {
        + send_confirmation_code(phone, code, booking_id)
        + send_booking_confirmed(client_id, details)
    }
}

package "Domain Layer" {
    class Booking <<Domain Entity>> {
        + id: str
        + client_phone: str
        + master_id: str
        + service_id: str
        + slot_time: datetime
        + status: str
        + confirm(code)
        + cancel(reason)
    }

    class Slot <<Domain Entity>> {
        + id: str
        + master_id: str
        + start_time: datetime
        + end_time: datetime
        + status: str
        + lock(booking_id)
        + unlock()
    }

    class Master <<Domain Entity>> {
        + id: str
        + name: str
        + specialty: str
        + rating: float
    }
}

BookingController ..> CreateBookingUseCase : использует
BookingController ..> CancelBookingUseCase : использует
BookingController ..> GetAvailableSlotsUseCase : использует

CreateBookingUseCase <|.. BookingService : реализует
CancelBookingUseCase <|.. BookingService : реализует
GetAvailableSlotsUseCase <|.. BookingService : реализует

BookingService --> BookingRepository : зависит
BookingService --> SlotRepository : зависит
BookingService --> NotificationService : зависит

BookingService ..> Booking : манипулирует
BookingService ..> Slot : манипулирует

BookingRepository <|.. InMemoryBookingRepository : реализует
NotificationService <|.. ConsoleNotificationService : реализует

Booking "1" *-- "many" Slot : references
Booking "1" --> "1" Master : belongs to

@enduml
```

## Объяснение портов

**Входящие порты (Inbound Ports):**
- `CreateBookingUseCase`: Служит точкой входа для операций создания брони (например, из REST контроллера). Определяет метод, принимающий команду с данными клиента, мастера, услуги и времени, и возвращающий ID созданной брони.
- `CancelBookingUseCase`: Служит точкой входа для отмены существующей брони. Определяет метод, принимающий ID брони и причину отмены, и возвращающий статус операции.
- `GetAvailableSlotsUseCase`: Служит точкой входа для получения свободных слотов мастера. Определяет метод, принимающий ID мастера и дату, и возвращающий список доступных временных интервалов.

**Исходящие порты (Outbound Ports):**
- `BookingRepository`: Выступает интерфейсом хранилища (базы данных) броней. Его реализуют конкретные адаптеры (например, `InMemoryBookingRepository`). Предоставляет методы для сохранения, поиска и удаления броней.
- `SlotRepository`: Интерфейс для взаимодействия с хранилищем временных слотов мастера. Позволяет блокировать, освобождать и искать свободные слоты без привязки к конкретной БД.
- `NotificationService`: Интерфейс для взаимодействия с внешними сервисами уведомлений (SMS, Push). Позволяет приложению отправлять код подтверждения и уведомления о статусе брони без привязки к конкретному провайдеру.

## Принципы SOLID

- **Dependency Inversion Principle (DIP)**: `BookingService` зависит от абстракций `BookingRepository`, `SlotRepository` и `NotificationService`, а не от их реализаций. Сама реализация внедряется через DI контейнер.
- **Single Responsibility Principle (SRP)**: Доменный слой (сущности Booking, Slot, Master) отвечают только за представление данных и внутреннюю бизнес-логику; Application-слой (BookingService) оркестрирует процесс бронирования; Infrastructure-слой (контроллеры, репозитории) отвечает за ввод/вывод и внешние интеграции.
- **Open/Closed Principle (OCP)**: Можно добавить новый адаптер (например, `PostgreSQLBookingRepository` или `TwilioSmsAdapter`), не изменяя существующий код Application и Domain слоёв.
- **Liskov Substitution Principle (LSP)**: Любая реализация порта `BookingRepository` (InMemory, PostgreSQL, MongoDB) может быть заменена другой без изменения `BookingService`.
- **Interface Segregation Principle (ISP)**: Порты разделены по специфичным use-case'ам: `CreateBookingUseCase` не зависит от методов `CancelBookingUseCase`. Клиенты не вынуждены зависеть от методов, которые они не используют.
```