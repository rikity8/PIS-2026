<p align="center">Министерство образования Республики Беларусь</p>
<p align="center">Учреждение образования</p>
<p align="center">"Брестский Государственный технический университет"</p>
<p align="center">Кафедра ИИТ</p>
<br><br><br><br><br><br>
<p align="center"><strong>Лабораторная работа №9</strong></p>
<p align="center"><strong>По дисциплине:</strong> "Проектирование интернет-систем"</p>
<p align="center"><strong>Тема:</strong> "Protocol Buffers и gRPC"</p>
<br><br><br><br><br><br>
<p align="right"><strong>Выполнил:</strong></p>
<p align="right">Студент 3 курса</p>
<p align="right">Группа ПО-13</p>
<p align="right">Козюта О.А.</p>
<p align="right"><strong>Проверил:</strong></p>
<p align="right">Несюк А.Н.</p>
<br><br><br><br><br>
<p align="center"><strong>Брест 2026</strong></p>

---

## Цель работы

Заменить REST API на gRPC для межсервисной коммуникации в сервисе бронирования "Бьюти-бронь".

---

## Вариант №7 - Бьюти-бронь (Booking Service)

**Питч:** Мастера заняты, вы - записаны.

**Ядро домена:** Бронирование (Booking), Мастер (Master), Временной слот (Slot)

---

## Ход выполнения работы

### 1. Протофайлы (.proto)

**booking_service.proto:**

```protobuf
syntax = "proto3";

package booking;

service BookingService {
  // Unary RPC: создание брони
  rpc CreateBooking(CreateBookingRequest) returns (CreateBookingResponse);
  
  // Unary RPC: получение брони по ID
  rpc GetBooking(GetBookingRequest) returns (Booking);
  
  // Unary RPC: подтверждение брони
  rpc ConfirmBooking(ConfirmBookingRequest) returns (ConfirmBookingResponse);
  
  // Unary RPC: отмена брони
  rpc CancelBooking(CancelBookingRequest) returns (CancelBookingResponse);
  
  // Server-side streaming: поток обновлений статуса брони
  rpc StreamBookingStatus(StreamBookingStatusRequest) returns (stream BookingStatusUpdate);
  
  // Client-side streaming: массовое создание броней
  rpc BatchCreateBookings(stream CreateBookingRequest) returns (BatchCreateBookingsResponse);
}

message CreateBookingRequest {
  string client_phone = 1;
  string client_name = 2;
  string master_id = 3;
  string service_id = 4;
  string slot_time = 5;
}

message CreateBookingResponse {
  string booking_id = 1;
  string status = 2;
  string confirmation_code = 3;
}

message GetBookingRequest {
  string booking_id = 1;
}

message Booking {
  string id = 1;
  string client_phone = 2;
  string client_name = 3;
  string master_id = 4;
  string service_id = 5;
  string slot_time = 6;
  string status = 7;
  string created_at = 8;
  string confirmed_at = 9;
}

message ConfirmBookingRequest {
  string booking_id = 1;
  string confirmation_code = 2;
}

message ConfirmBookingResponse {
  bool success = 1;
  string message = 2;
}

message CancelBookingRequest {
  string booking_id = 1;
  string reason = 2;
  string cancelled_by = 3;
}

message CancelBookingResponse {
  bool success = 1;
  string message = 2;
}

message StreamBookingStatusRequest {
  string booking_id = 1;
}

message BookingStatusUpdate {
  string booking_id = 1;
  string old_status = 2;
  string new_status = 3;
  string updated_at = 4;
  string message = 5;
}

message BatchCreateBookingsResponse {
  int32 total = 1;
  int32 succeeded = 2;
  int32 failed = 3;
  repeated string booking_ids = 4;
  repeated string errors = 5;
}
```

---

### 2. gRPC Server

**Реализованные методы:**

| Метод | Тип | Описание |
|-------|-----|----------|
| `CreateBooking` | Unary | Создание брони, возвращает ID и код подтверждения |
| `GetBooking` | Unary | Получение брони по ID |
| `ConfirmBooking` | Unary | Подтверждение брони по SMS-коду |
| `CancelBooking` | Unary | Отмена брони |
| `StreamBookingStatus` | Server streaming | Real-time обновления статуса |
| `BatchCreateBookings` | Client streaming | Массовое создание броней |

**Код сервера (основные методы):**

```python
class BookingServicer(booking_service_pb2_grpc.BookingServiceServicer):
    
    def CreateBooking(self, request, context):
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        confirmation_code = f"{random.randint(0, 999999):06d}"
        
        bookings_db[booking_id] = {
            "id": booking_id,
            "client_phone": request.client_phone,
            "master_id": request.master_id,
            "service_id": request.service_id,
            "slot_time": request.slot_time,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "confirmation_code": confirmation_code
        }
        
        publish_status_update(booking_id, "", "pending")
        
        return booking_service_pb2.CreateBookingResponse(
            booking_id=booking_id,
            status="pending",
            confirmation_code=confirmation_code
        )
    
    def StreamBookingStatus(self, request, context):
        booking_id = request.booking_id
        
        booking = bookings_db.get(booking_id)
        if booking:
            yield booking_service_pb2.BookingStatusUpdate(
                booking_id=booking_id,
                new_status=booking["status"],
                message=f"Current status: {booking['status']}"
            )
        
        while context.is_active():
            if event_queue:
                yield event_queue.pop(0)
            time.sleep(0.1)
```

---

### 3. gRPC Client

**Код клиента:**

```python
class BookingServiceClient:
    
    def __init__(self, host: str = 'localhost:50051'):
        self.channel = grpc.insecure_channel(host)
        self.stub = booking_service_pb2_grpc.BookingServiceStub(self.channel)
    
    def create_booking(self, client_phone: str, master_id: str, 
                       service_id: str, slot_time: str, client_name: str = ""):
        request = booking_service_pb2.CreateBookingRequest(
            client_phone=client_phone,
            master_id=master_id,
            service_id=service_id,
            slot_time=slot_time
        )
        response = self.stub.CreateBooking(request)
        return response.booking_id, response.confirmation_code
    
    def get_booking(self, booking_id: str):
        request = booking_service_pb2.GetBookingRequest(booking_id=booking_id)
        return self.stub.GetBooking(request)
    
    def confirm_booking(self, booking_id: str, code: str):
        request = booking_service_pb2.ConfirmBookingRequest(
            booking_id=booking_id,
            confirmation_code=code
        )
        response = self.stub.ConfirmBooking(request)
        return response.success
```

**Результат вызова RPC:**

```
==================================================
gRPC Client Demo - Booking Service
==================================================

Booking created: BK-3F7A2B9C, code: 482591
Booking details: id: "BK-3F7A2B9C"
client_phone: "+375291234567"
status: "pending"

Starting status stream...
[UPDATE] pending: Current status: pending
[UPDATE] confirmed: Status changed from pending to confirmed
```

---

### 4. Server-Side Streaming

**Сценарий:**
Клиент подписывается на обновления статуса конкретной брони через `StreamBookingStatus`. Сервер отправляет текущий статус и все последующие изменения в real-time.

**Схема работы:**

```
Клиент                    Сервер
   |                         |
   |---StreamBookingStatus-->|
   |                         |
   |<---Current: pending-----|
   |                         |
   |<---Status: confirmed----| (после подтверждения)
   |                         |
   |<---Status: completed----| (после выполнения)
```

**Вывод stream:**

```
Subscribing to status updates for BK-3F7A2B9C

[UPDATE] pending: Current status: pending
[UPDATE] confirmed: Status changed from pending to confirmed
[UPDATE] completed: Status changed from confirmed to completed
[STREAM] Stream ended
```

---

## Структура проекта

```
lab-09/
├── Report.md
├── proto/
│   └── booking_service.proto
├── grpc/
│   ├── server.py
│   ├── client.py
│   ├── booking_service_pb2.py (сгенерирован)
│   └── booking_service_pb2_grpc.py (сгенерирован)
└── tests/
    └── test_grpc.py
```

---

## Генерация кода из proto

```bash
python -m grpc_tools.protoc -I./proto \
    --python_out=./grpc \
    --grpc_python_out=./grpc \
    ./proto/booking_service.proto
```

---

## Запуск

```bash
# Терминал 1 - Запуск сервера
python grpc/server.py

# Терминал 2 - Запуск клиента
python grpc/client.py
```

---


## Контрольные вопросы

1. **В чём преимущество gRPC над REST?**
   - HTTP/2 (мультиплексирование, сжатие заголовков), Protobuf (бинарный формат, быстрее JSON), строгая типизация через .proto, встроенная поддержка streaming (server/client/bidirectional).

2. **Почему Protocol Buffers быстрее JSON?**
   - Protobuf использует бинарный формат сериализации (меньше объём данных), не хранит имена полей (только числовые теги), быстрее парсится без анализа строк.

3. **Зачем нужен streaming в gRPC?**
   - Для real-time обновлений (Server streaming), загрузки больших файлов (Client streaming), чатов и игр (Bidirectional streaming).

---

## Ссылка на репозиторий

👉 **GitHub:** https://github.com/KoziutaOlga/PIS-2026

---

## Вывод

В ходе лабораторной работы реализован gRPC сервер для сервиса бронирования "Бьюти-бронь". Определены 6 RPC методов (4 unary, 1 server-side streaming, 1 client-side streaming). Созданы клиент и тесты. Произведена генерация кода из .proto файла.

---

**Дата выполнения:** 17.04.2026  
**Оценка:** _____________  
**Подпись преподавателя:** _____________
```