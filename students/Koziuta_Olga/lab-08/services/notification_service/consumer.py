"""Simple notification consumer (без RabbitMQ)."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from event_bus.rabbitmq_config import EventConsumer


class NotificationHandler:
    def __init__(self):
        self.consumer = EventConsumer(self.handle_event)
    
    def handle_event(self, event_type: str, data: dict):
        print(f"\n{'='*50}")
        print(f"[NOTIFICATION] Event: {event_type}")
        
        if event_type == "booking_created":
            print(f"📱 SMS to {data.get('client_phone')}")
            print(f"🔐 Code: {data.get('code')}")
            print(f"✉️ Your booking has been created!")
        elif event_type == "booking_confirmed":
            print(f"✅ Booking {data.get('booking_id')} confirmed!")
        elif event_type == "booking_cancelled":
            print(f"❌ Booking {data.get('booking_id')} cancelled!")
        
        print(f"{'='*50}\n")
    
    def start(self):
        print("Starting Notification Service...")
        self.consumer.start_consuming()


if __name__ == "__main__":
    handler = NotificationHandler()
    handler.start()