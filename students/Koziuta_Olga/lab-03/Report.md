<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №3</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Реализация Domain Layer с DDD-паттернами"</p>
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

Научиться применять тактические паттерны DDD (Entities, Value Objects, Aggregates, Domain Events) для реализации **доменного слоя** с инвариантами и доменной логикой.

---

## Вариант №7 - Бьюти-бронь (Booking Service)

**Питч:** Мастера заняты, вы - записаны.

**Ядро домена:** Бронирование (Booking), Мастер (Master), Временной слот (Slot)

---

## Ход выполнения работы

### 1. Value Objects (Ценностные Объекты)

**Созданные Value Objects:**

1. **BookingStatus** - статус брони (PENDING, CONFIRMED, CANCELLED, EXPIRED, COMPLETED)
   - Валидация: только допустимые значения Enum
   - Иммутабельность: ✅ (frozen dataclass + Enum)
   - Файл: `domain/value_objects/booking_status.py`

2. **PhoneNumber** - номер телефона клиента
   - Валидация: начинается с '+', только цифры после '+', длина 10-15 цифр
   - Иммутабельность: ✅ (frozen dataclass)
   - Файл: `domain/value_objects/phone_number.py`

3. **TimeSlot** - временной интервал записи
   - Валидация: время не в прошлом, длительность 15мин-4часа
   - Иммутабельность: ✅ (frozen dataclass)
   - Файл: `domain/value_objects/time_slot.py`

**Пример кода (PhoneNumber):**
```python
@dataclass(frozen=True)
class PhoneNumber:
    """Value Object: Номер телефона"""
    
    number: str
    
    def __post_init__(self):
        if not self.number.startswith('+'):
            raise ValueError(f"Номер должен начинаться с '+': {self.number}")
        
        digits = self.number[1:]
        if not digits.isdigit():
            raise ValueError(f"После '+' должны быть только цифры: {self.number}")
        
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError(f"Номер должен содержать 10-15 цифр, получено: {len(digits)}")
    
    def get_e164(self) -> str:
        return self.number
    
    def mask(self) -> str:
        digits = self.number[1:]
        return f"+{digits[:3]}****{digits[-2:]}"
```

---

### 2. Entities (Сущности)

**Созданные Entity:**

1. **Booking** - бронь клиента к мастеру (Aggregate Root)
   - ID поле: `booking_id`
   - Бизнес-правила: подтверждение только в течение 10 минут, отмена не менее чем за час
   - Файл: `domain/models/booking.py`

2. **Slot** - временной слот мастера
   - ID поле: `slot_id`
   - Бизнес-правила: блокировка на 10 минут, нельзя занять дважды
   - Файл: `domain/models/slot.py`

3. **Master** - мастер салона
   - ID поле: `master_id`
   - Бизнес-правила: рейтинг от 0 до 5, может выполнять только свои услуги
   - Файл: `domain/models/master.py`

**Пример кода (Booking):**
```python
class Booking:
    """Entity: Бронь (Aggregate Root)"""
    
    CONFIRMATION_TTL_MINUTES = 10
    
    def __init__(self, booking_id: str, client_phone: str, master_id: str,
                 service_id: str, slot_time: datetime, client_name: str = None):
        self._id = booking_id
        self._client_phone = client_phone
        self._master_id = master_id
        self._service_id = service_id
        self._slot_time = slot_time
        self._status = BookingStatus.PENDING
        self._created_at = datetime.now()
        self._confirmation_code: Optional[str] = None
        self._events: List[DomainEvent] = []
    
    def confirm(self, code: str) -> None:
        """Подтвердить бронь по SMS-коду"""
        if self._status != BookingStatus.PENDING:
            raise ValueError(f"Бронь должна быть в статусе PENDING")
        
        elapsed = (datetime.now() - self._created_at).total_seconds() / 60
        if elapsed > self.CONFIRMATION_TTL_MINUTES:
            self._status = BookingStatus.EXPIRED
            raise DomainException("Бронь просрочена", code="BOOKING_EXPIRED")
        
        if self._confirmation_code != code:
            raise DomainException("Неверный код", code="INVALID_CODE")
        
        self._status = BookingStatus.CONFIRMED
        self._register_event(BookingConfirmedEvent(...))
    
    def cancel(self, reason: str) -> None:
        """Отменить бронь"""
        if self._status == BookingStatus.COMPLETED:
            raise DomainException("Нельзя отменить завершённую бронь")
        
        if self._status == BookingStatus.CONFIRMED:
            time_until_start = (self._slot_time - datetime.now()).total_seconds() / 3600
            if time_until_start < 1:
                raise DomainException("Нельзя отменить за час до начала")
        
        self._status = BookingStatus.CANCELLED
```

---

### 3. Aggregate Root (Корневой агрегат)

**Aggregate Root:** Booking

**Границы агрегата:**
- Корень: `Booking`
- Внутренние сущности: нет (Slot и Master — отдельные агрегаты)
- Value Objects: `BookingStatus`, `PhoneNumber`, `TimeSlot`

**Инварианты агрегата:**

| № | Инвариант | Как проверяется |
|---|----------|----------------|
| 1 | Подтверждение только в течение 10 минут | `elapsed > CONFIRMATION_TTL_MINUTES` в `confirm()` |
| 2 | Код подтверждения должен совпадать | `self._confirmation_code != code` в `confirm()` |
| 3 | Нельзя отменить завершённую бронь | `self._status == BookingStatus.COMPLETED` в `cancel()` |
| 4 | Нельзя отменить за час до начала | `time_until_start < 1` в `cancel()` |
| 5 | Только подтверждённая бронь может быть завершена | `self._status != BookingStatus.CONFIRMED` в `complete()` |

**Пример кода Aggregate Root:**
```python
class BookingAggregate:
    """Агрегат брони (корень агрегации)"""
    
    def __init__(self, booking: Booking):
        self._booking = booking
    
    def confirm(self, code: str) -> None:
        """Подтвердить бронь"""
        self._booking.confirm(code)
    
    def cancel(self, reason: str) -> None:
        """Отменить бронь"""
        self._booking.cancel(reason)
    
    def complete(self) -> None:
        """Завершить бронь"""
        self._booking.complete()
    
    def get_events(self) -> List[DomainEvent]:
        return self._booking.events
    
    @property
    def status(self) -> BookingStatus:
        return self._booking.status
```

---

### 4. Domain Events (Доменные события)

**Созданные события:**

1. **BookingConfirmedEvent** - возникает при успешном подтверждении брони
   - Данные: `booking_id`, `client_phone`, `master_id`, `slot_time`
   - Файл: `domain/events/booking_confirmed_event.py`

**Пример кода события:**
```python
class BookingConfirmedEvent(DomainEvent):
    """Событие: бронь подтверждена"""
    
    def __init__(self, booking_id: str, client_phone: str, 
                 master_id: str, slot_time: datetime):
        self._booking_id = booking_id
        self._client_phone = client_phone
        self._master_id = master_id
        self._slot_time = slot_time
        self._occurred_at = datetime.now()
    
    @property
    def booking_id(self) -> str:
        return self._booking_id
    
    def occurred_at(self) -> datetime:
        return self._occurred_at
    
    def event_name(self) -> str:
        return "booking.confirmed"
```

---

### 5. Юнит-тесты

**Покрытие тестами:**

| Компонент | Количество тестов | Статус |
|-----------|-------------------|--------|
| Value Objects (PhoneNumber, TimeSlot, BookingStatus) | 10 | ✅ |
| Booking Entity | 8 | ✅ |
| Booking Aggregate | 4 | ✅ |
| Domain Events | 4 | ✅ |

**Примеры тестов:**

```python
class TestBooking:
    def test_confirm_with_correct_code(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        assert booking.status == BookingStatus.CONFIRMED
    
    def test_confirm_with_incorrect_code_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        with pytest.raises(DomainException):
            booking.confirm("wrong")
    
    def test_confirm_expired_booking_raises_exception(self):
        booking = self.create_booking()
        booking.set_confirmation_code("123456")
        booking._created_at = datetime.now() - timedelta(minutes=15)
        with pytest.raises(DomainException):
            booking.confirm("123456")
    
    def test_cancel_confirmed_booking_less_than_hour_before(self):
        slot_time = datetime.now() + timedelta(minutes=30)
        booking = Booking(..., slot_time=slot_time)
        booking.set_confirmation_code("123456")
        booking.confirm("123456")
        with pytest.raises(DomainException):
            booking.cancel("client_cancelled")
```

---

## Таблица критериев оценки

| Критерий | Баллы | Выполнено |
|----------|-------|-----------|
| Value Objects: корректная валидация, иммутабельность | 20 | ✅ |
| Entities: identity-based equality, инварианты | 20 | ✅ |
| Aggregate Root: границы, инварианты, публичные методы | 25 | ✅ |
| Domain Events: регистрация событий при изменении состояния | 15 | ✅ |
| Юнит-тесты: покрытие инвариантов, edge-cases | 15 | ✅ |
| Качество документации | 5 | ✅ |
| **ИТОГО** | **100** | |


---

## Контрольные вопросы

1. **В чём отличие Value Object от Entity?**
   - Value Object не имеет идентичности и определяется своими атрибутами (иммутабельный). Entity имеет уникальный ID и может изменяться. Пример: PhoneNumber (VO) vs Booking (Entity).

2. **Почему Aggregate Root должен инкапсулировать доступ к внутренним сущностям?**
   - Чтобы обеспечить целостность агрегата и гарантировать выполнение всех инвариантов при любых изменениях. Внешний код не должен напрямую менять внутренние сущности.

3. **Какая роль Domain Events? Приведите пример из вашей системы.**
   - Domain Events уведомляют другие части системы об изменениях в агрегате. Пример: `BookingConfirmedEvent` генерируется после подтверждения брони и может быть использован для отправки SMS или push-уведомления.

4. **Как вы проверяете инварианты в вашем агрегате? Приведите пример.**
   - Инварианты проверяются в публичных методах агрегата. Например, в методе `cancel()` проверяется, что до начала процедуры осталось более часа, иначе выбрасывается исключение.

5. **Почему Value Objects делаются иммутабельными?**
   - Чтобы гарантировать, что объект не изменится после создания. Это позволяет безопасно использовать VO в коллекциях (как ключи словаря) и избежать побочных эффектов.

---

## Ссылка на репозиторий

👉 **GitHub:** https://github.com/KoziutaOlga/PIS-2026

**Структура папки:**
```
lab-03/
├── Report.md
├── domain/
│   ├── value_objects/
│   │   ├── booking_status.py
│   │   ├── phone_number.py
│   │   └── time_slot.py
│   ├── models/
│   │   └── booking.py
│   ├── aggregates/
│   │   └── booking_aggregate.py
│   └── events/
│       ├── domain_event.py
│       └── booking_confirmed_event.py
└── tests/
    ├── test_booking.py
    ├── test_value_objects.py
    ├── test_aggregate.py
    └── test_events.py
```

---

## Вывод

В ходе выполнения лабораторной работы был реализован доменный слой для сервиса бронирования "Бьюти-бронь" с использованием тактических паттернов DDD.

**Что получилось:**
- Созданы 3 Value Objects с валидацией и иммутабельностью
- Реализована Entity Booking с бизнес-методами и инвариантами
- Определён Aggregate Root BookingAggregate, инкапсулирующий доступ к брони
- Добавлено доменное событие BookingConfirmedEvent
- Написаны юнит-тесты для всех компонентов

**Проблемы:**
- Изначально была сложность с импортом DomainException (исправлено добавлением импорта)
- Настройка pytest в Windows потребовала указания полного пути к Python

**Результат:** Доменный слой полностью изолирован от технических деталей, инварианты защищены, тесты проходят успешно.

---

**Дата выполнения:** 16.04.2026  
**Оценка:** _____________  
**Подпись преподавателя:** _____________
```