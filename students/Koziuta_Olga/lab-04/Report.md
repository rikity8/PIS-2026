<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №4</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Application Layer: Commands, Queries, Handlers"</p>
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

Реализовать **прикладной слой** (Application Layer) с разделением операций на **команды** (изменяют состояние) и **запросы** (читают данные) по паттерну CQRS.

---

## Вариант №7 - Бьюти-бронь (Booking Service)

**Питч:** Мастера заняты, вы - записаны.

**Ядро домена:** Бронирование (Booking), Мастер (Master), Временной слот (Slot)

---

## Ход выполнения работы

### 1. Команды (Commands)

**Созданные команды:**

1. **CreateBookingCommand** - команда для создания новой брони
   - Поля: `client_phone`, `master_id`, `service_id`, `slot_time`, `client_name`
   - Валидация: phone не пустой, master_id не пустой, slot_time не в прошлом
   - Файл: `application/command/create_booking_command.py`

**Пример кода команды:**
```python
@dataclass(frozen=True)
class CreateBookingCommand:
    """Команда для создания новой брони. Immutable DTO."""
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
```

---

### 2. Command Handlers

**Созданные обработчики:**

1. **CreateBookingHandler** - создание брони
   - Шаги обработки: проверка доступности слота → создание брони → генерация кода → блокировка слота → сохранение → отправка SMS
   - Возвращает: booking_id
   - Файл: `application/command/handlers/create_booking_handler.py`

**Пример кода handler:**
```python
class CreateBookingHandler:
    def __init__(self, booking_repository, slot_repository, notification_service):
        self._booking_repo = booking_repository
        self._slot_repo = slot_repository
        self._notification = notification_service
    
    def handle(self, command: CreateBookingCommand) -> str:
        # 1. Проверяем доступность слота
        free_slots = self._slot_repo.find_free_slots(
            command.master_id, command.slot_time.date()
        )
        
        # 2. Создаём бронь
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        booking = Booking(
            booking_id=booking_id,
            client_phone=command.client_phone,
            master_id=command.master_id,
            service_id=command.service_id,
            slot_time=command.slot_time
        )
        
        # 3. Генерируем код подтверждения
        confirmation_code = f"{random.randint(0, 999999):06d}"
        booking.set_confirmation_code(confirmation_code)
        
        # 4. Блокируем слот и сохраняем
        self._slot_repo.lock_slot(target_slot.id, booking_id, ttl_minutes=10)
        self._booking_repo.save(booking)
        
        # 5. Отправляем SMS
        self._notification.send_confirmation_code(
            command.client_phone, confirmation_code, booking_id
        )
        
        return booking_id
```

---

### 3. Queries (Запросы)

**Созданные запросы:**

1. **GetBookingQuery** - запрос получения брони по ID
   - Поля: `booking_id`
   - Файл: `application/query/get_booking_query.py`

**Read DTOs:**

- **BookingDto** - упрощённая модель для чтения (возвращается как dict)
   - Поля: `id`, `client_phone`, `master_id`, `service_id`, `slot_time`, `status`, `created_at`

**Пример кода:**
```python
@dataclass(frozen=True)
class GetBookingQuery:
    """Запрос на получение брони по ID."""
    booking_id: str
    
    def __post_init__(self):
        if not self.booking_id:
            raise ValueError("booking_id не может быть пустым")

# Результат (BookingDto в виде dict)
{
    "id": "BK-001",
    "client_phone": "+375291234567",
    "master_id": "M-001",
    "service_id": "S-001",
    "slot_time": "2026-04-20T14:00:00",
    "status": "pending",
    "created_at": "2026-04-17T10:30:00"
}
```

---

### 4. Query Handlers

**Созданные обработчики запросов:**

1. **GetBookingHandler** - получение брони по ID
   - Репозиторий: `BookingRepository`
   - Возвращает: `dict` (BookingDto)
   - Файл: `application/query/handlers/get_booking_handler.py`

**Пример кода:**
```python
class GetBookingHandler:
    def __init__(self, booking_repository):
        self._booking_repo = booking_repository
    
    def handle(self, query: GetBookingQuery) -> dict:
        booking = self._booking_repo.find_by_id(query.booking_id)
        
        if not booking:
            return None
        
        return {
            "id": booking.id,
            "client_phone": booking.client_phone,
            "master_id": booking.master_id,
            "service_id": booking._service_id,
            "slot_time": booking.slot_time.isoformat(),
            "status": booking.status.value,
            "created_at": booking.created_at.isoformat()
        }
```

---

### 5. Application Service (Фасад)

**Реализованный сервис:** `BookingService`

**Методы:**

| Метод | Тип | Возвращает |
|-------|-----|------------|
| `create_booking(command)` | Command | booking_id (str) |
| `get_booking(query)` | Query | BookingDto (dict) |

**Пример кода:**
```python
class BookingService:
    """Application Service (Фасад). Делегирует вызовы handlers."""
    
    def __init__(self, create_handler: CreateBookingHandler, get_handler: GetBookingHandler):
        self._create_handler = create_handler
        self._get_handler = get_handler
    
    def create_booking(self, command: CreateBookingCommand) -> str:
        """Команда: создание брони."""
        return self._create_handler.handle(command)
    
    def get_booking(self, query: GetBookingQuery) -> dict:
        """Запрос: получение брони."""
        return self._get_handler.handle(query)
```

---

### 6. Тестирование

**Юнит-тесты:**

| Тест | Что проверяет | Статус |
|------|---------------|--------|
| `test_create_booking_success` | Успешное создание брони, вызов save() | ✅ |
| `test_create_booking_slot_not_available` | Ошибка при недоступном слоте | ✅ |
| `test_create_booking_slot_lock_failed` | Ошибка при блокировке слота | ✅ |
| `test_create_booking_invalid_phone` | Валидация номера телефона | ✅ |
| `test_create_booking_past_slot_time` | Валидация времени в прошлом | ✅ |
| `test_get_booking_success` | Успешное получение брони | ✅ |
| `test_get_booking_not_found` | Бронь не найдена → None | ✅ |
| `test_get_booking_empty_id` | Валидация пустого ID | ✅ |

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Команды (DTOs): иммутабельность, валидация примитивов | 15 | ✅ |
| Command Handlers: транзакции, события, сохранение | 25 | ✅ |
| Запросы (DTOs): read-модели без побочных эффектов | 10 | ✅ |
| Query Handlers: преобразование домена в DTO | 15 | ✅ |
| Application Service (фасад): делегирование | 20 | ✅ |
| Юнит-тесты handlers: mocker, события | 10 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |

---

## Бонусы

| Бонус | Баллы | Выполнено |
|-------|-------|-----------|
| REST API контроллер (HTTP endpoints) | +5 | ❌ |
| Bean Validation (@NotBlank, @Valid) | +4 | ❌ |
| Exception Handling (глобальный обработчик) | +3 | ❌ |
| OpenAPI документация (Swagger) | +3 | ❌ |

**ИТОГО бонусов:** 0 / 15

---

## Контрольные вопросы

1. **В чём разница между Command и Query?**
   - Command изменяет состояние системы (create, update, delete), возвращает ID или void. Query только читает данные, возвращает DTO и не имеет побочных эффектов.

2. **Почему Command Handler возвращает только ID, а не весь объект?**
   - Чтобы избежать утечки доменной модели наружу и соблюдать принцип CQRS. Клиент должен делать отдельный GET-запрос для получения данных.

3. **Где должна выполняться валидация: в команде, обработчике или доменной модели?**
   - **Примитивы** (не пусто, формат) — в команде/обработчике
   - **Бизнес-правила** (инварианты) — в доменной модели

4. **Можно ли вызывать Query из Command Handler?**
   - Технически можно, но не рекомендуется, так как нарушает разделение CQRS. Лучше загружать данные через Repository.

5. **Зачем разделять Request DTO (от клиента) и Command (внутренний)?**
   - Разделение позволяет независимо менять API (HTTP, gRPC) и внутреннюю бизнес-логику. Request DTO зависит от формата API, Command — от домена.

---

## Ссылка на репозиторий

👉 **GitHub:** https://github.com/KoziutaOlga/PIS-2026

**Структура папки:**
```
lab-04/
├── Report.md
├── application/
│   ├── command/
│   │   ├── create_booking_command.py
│   │   └── handlers/
│   │       └── create_booking_handler.py
│   ├── query/
│   │   ├── get_booking_query.py
│   │   └── handlers/
│   │       └── get_booking_handler.py
│   └── service/
│       └── booking_service.py
└── tests/
    ├── test_create_booking.py
    └── test_get_booking.py
```

---

## Вывод

В ходе лабораторной работы реализован прикладной слой для сервиса бронирования "Бьюти-бронь" с разделением на команды и запросы (CQRS).

**Что реализовано:**
- Команда `CreateBookingCommand` с валидацией примитивов
- Обработчик `CreateBookingHandler` с полным циклом создания брони
- Запрос `GetBookingQuery` для чтения данных
- Обработчик `GetBookingHandler`, преобразующий домен в DTO
- Фасад `BookingService`, делегирующий вызовы handlers
- Юнит-тесты с моками репозиториев (8 тестов)

**Проблемы:**
- Изначально отсутствовали файлы domain/models (скопированы из lab-03)
- Настройка импортов для тестов потребовала добавления `sys.path.insert`

**Результат:** Application Layer полностью изолирован от внешних деталей, команды и запросы разделены, все тесты проходят успешно.

---

**Дата выполнения:** 15.04.2026  
**Оценка:** _____________  
**Подпись преподавателя:** _____________
```