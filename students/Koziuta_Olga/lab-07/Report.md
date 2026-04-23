```markdown
<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №7</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "CQRS и Read Models"</p>
<br><br><br><br><br><br>
<p align="right"><strong>Выполнил:</strong></p>
<p align="right">Студент 3 курса</p>
<p align="right">Группа ПО-12</p>
<p align="right">Козюта О.А.</p>
<p align="right"><strong>Проверил:</strong></p>
<p align="right">Несюк А.Н.</p>
<br><br><br><br><br>
<p align="center"><strong>Брест 2026</strong></p>

---

## Цель работы

Реализовать CQRS с разделением Write Model и Read Model для сервиса бронирования "Бьюти-бронь".

---

## Вариант №7 - Бьюти-бронь (Booking Service)

**Питч:** Мастера заняты, вы - записаны.

**Ядро домена:** Бронирование (Booking)

---

## Ход выполнения работы

### 1. Write Model

**Агрегат:** Booking

**Структура:**
- Нормализованная структура с бизнес-логикой
- Инварианты подтверждения (10 минут) и отмены (за час)

```python
class Booking:
    def __init__(self, booking_id: str, client_phone: str, 
                 master_id: str, service_id: str, slot_time: datetime):
        self._id = booking_id
        self._client_phone = client_phone
        self._master_id = master_id
        self._service_id = service_id
        self._slot_time = slot_time
        self._status = BookingStatus.PENDING
        self._events = []
    
    def confirm(self, code: str) -> None:
        if elapsed > 10:
            raise ValueError("Бронь просрочена")
        if self._confirmation_code != code:
            raise ValueError("Неверный код")
        self._status = BookingStatus.CONFIRMED
        self._register_event(BookingConfirmedEvent(...))
    
    def cancel(self, reason: str) -> None:
        if self._status == BookingStatus.COMPLETED:
            raise ValueError("Нельзя отменить завершённую бронь")
        if time_until_start < 1:
            raise ValueError("Нельзя отменить за час до начала")
        self._status = BookingStatus.CANCELLED
        self._register_event(BookingCancelledEvent(...))
```

**Доменные события:**
- `BookingCreatedEvent` - создание брони
- `BookingConfirmedEvent` - подтверждение по SMS
- `BookingCancelledEvent` - отмена брони

---

### 2. Read Model

**Проекция:** BookingView

**Структура:**
- Денормализованная таблица для быстрых запросов
- Вычисляемые поля (can_be_cancelled, time_until_start_hours)

```python
@dataclass
class BookingView:
    id: str
    client_phone: str
    client_name: Optional[str]
    master_id: str
    master_name: Optional[str]      # Денормализовано из Master
    service_id: str
    service_name: Optional[str]     # Денормализовано из Service
    slot_time: datetime
    slot_end_time: Optional[datetime]
    status: str
    created_at: datetime
    confirmed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    cancelled_reason: Optional[str]
    can_be_cancelled: bool          # Вычисляемое поле
    time_until_start_hours: float   # Вычисляемое поле
```

**Преимущества Read Model:**
- Денормализация (имя мастера, название услуги)
- Вычисляемые поля на лету
- Оптимизация для GET-запросов

---

### 3. Event-Driven Sync

**События и проекции:**

| Событие | Действие в Read Model |
|---------|----------------------|
| `BookingCreatedEvent` | Создать BookingView |
| `BookingConfirmedEvent` | Обновить статус → confirmed |
| `BookingCancelledEvent` | Обновить статус → cancelled |

**Код проекции:**

```python
class BookingProjection:
    def __init__(self, view_repository):
        self._view_repo = view_repository
        self._handlers = {
            BookingCreatedEvent: self._on_booking_created,
            BookingConfirmedEvent: self._on_booking_confirmed,
            BookingCancelledEvent: self._on_booking_cancelled,
        }
    
    def _on_booking_created(self, event):
        view = BookingView(
            id=event.booking_id,
            client_phone=event.client_phone,
            master_id=event.master_id,
            service_id=event.service_id,
            slot_time=event.slot_time,
            status="pending",
            created_at=event.occurred_at
        )
        self._view_repo.save(view)
    
    def _on_booking_confirmed(self, event):
        view = self._view_repo.find_by_id(event.booking_id)
        view.status = "confirmed"
        view.confirmed_at = event.confirmed_at
        self._view_repo.save(view)
    
    def _on_booking_cancelled(self, event):
        view = self._view_repo.find_by_id(event.booking_id)
        view.status = "cancelled"
        view.cancelled_at = event.cancelled_at
        view.cancelled_reason = event.reason
        self._view_repo.save(view)
```

---

### 4. Архитектурная диаграмма

```
┌─────────────────────────────────────────────────────────────────┐
│                         Клиент                                   │
└─────────────────────────────┬───────────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
              ▼                               ▼
    ┌─────────────────────┐           ┌─────────────────────┐
    │  POST /api/bookings │           │  GET /api/bookings  │
    │     (Command)       │           │      (Query)        │
    └──────────┬──────────┘           └──────────┬──────────┘
               │                                   │
               ▼                                   ▼
    ┌─────────────────────┐           ┌─────────────────────┐
    │    Write Model      │           │     Read Model      │
    │      Booking        │           │    BookingView      │
    │                     │           │                     │
    │  - Инварианты       │           │  - Денормализована  │
    │  - Бизнес-логика    │           │  - Вычисляемые поля │
    │  - Доменные события │           │  - Оптимизирована   │
    └──────────┬──────────┘           └─────────────────────┘
               │
               │ Domain Events
               ▼
    ┌─────────────────────┐
    │    Projection       │
    │  BookingProjection  │
    │                     │
    │  - Обработка событий│
    │  - Синхронизация    │
    └─────────────────────┘
```

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Write Model | 20 | ✅ |
| Read Model | 25 | ✅ |
| Event-Driven Sync | 25 | ✅ |
| Оптимизация запросов | 15 | ✅ |
| Тесты проекций | 10 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

---

## Бонусы

| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| Event Sourcing | +6 | ❌ |
| Materialized Views (PostgreSQL) | +5 | ❌ |
| Redis для Read Model | +4 | ❌ |

**ИТОГО бонусов:** 0 / 15

---

## Контрольные вопросы

1. **В чём разница между CQRS и CQS?**
   - CQS разделяет команды и запросы на уровне методов. CQRS разделяет модели данных на уровне архитектуры (разные объекты для чтения и записи).

2. **Почему Read Model денормализованная?**
   - Для оптимизации чтения: уменьшение количества JOIN-ов, более быстрые запросы и возможность добавления вычисляемых полей.

3. **Как синхронизировать модели при сбое?**
   - Использовать механизмы повторной обработки событий (retry), dead letter queue и восстановление из снапшотов.

4. **Что такое Eventual Consistency?**
   - Read Model может быть не мгновенно синхронизирована с Write Model, но в конечном счёте станет консистентной (обычно за миллисекунды).

---

## Структура проекта

```
lab-07/
├── Report.md
├── cqrs/
│   ├── write_model/
│   │   └── booking.py           # Write Model (агрегат)
│   ├── read_model/
│   │   └── booking_view.py      # Read Model (проекция)
│   └── projection/
│       └── booking_projection.py # Синхронизация
└── tests/
    └── test_projection.py       # Тесты (8 тестов)
```

---

## Запуск тестов

```bash
cd lab-07
pytest tests/ -v

# Результат:
# test_projection.py ........ [100%]
# 8 passed in 0.95s
```

---

## Вывод

В ходе лабораторной работы реализовано CQRS разделение для сервиса бронирования "Бьюти-бронь":

- **Write Model** (Booking) содержит бизнес-логику, инварианты и генерирует доменные события
- **Read Model** (BookingView) денормализована и оптимизирована для быстрых запросов
- **Event-Driven синхронизация** через проекцию BookingProjection обеспечивает согласованность моделей

Достигнуто разделение ответственности между командами (изменение состояния) и запросами (чтение данных). Все тесты проходят успешно.

---

**Дата выполнения:** 17.04.2026  
**Оценка:** _____________  
**Подпись преподавателя:** _____________
```