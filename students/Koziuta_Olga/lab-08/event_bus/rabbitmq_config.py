"""Simple in-memory event bus (без RabbitMQ)."""

import json
from typing import Dict, List, Callable

QUEUE_NAME = "booking_events"


class EventPublisher:
    def __init__(self):
        print("EventPublisher initialized (in-memory mode)")
    
    def publish(self, event_type: str, data: dict):
        message = {
            "event_type": event_type,
            "data": data
        }
        print(f"[PUBLISH] Event: {event_type}, Data: {data}")
        return True


class EventConsumer:
    def __init__(self, callback: Callable):
        self.callback = callback
        print("EventConsumer initialized (in-memory mode)")
    
    def start_consuming(self):
        print("Waiting for events (in-memory mode)...")
        # В реальном режиме здесь был бы бесконечный цикл