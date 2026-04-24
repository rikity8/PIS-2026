"""gRPC Client for Booking Service."""

import grpc
import time
import threading
from datetime import datetime, timedelta

import booking_service_pb2
import booking_service_pb2_grpc


class BookingServiceClient:
    
    def __init__(self, host: str = 'localhost:50051'):
        self.channel = grpc.insecure_channel(host)
        self.stub = booking_service_pb2_grpc.BookingServiceStub(self.channel)
    
    def create_booking(self, client_phone: str, master_id: str, 
                       service_id: str, slot_time: str, client_name: str = ""):
        request = booking_service_pb2.CreateBookingRequest(
            client_phone=client_phone,
            client_name=client_name,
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
    
    def cancel_booking(self, booking_id: str, reason: str, cancelled_by: str = "client"):
        request = booking_service_pb2.CancelBookingRequest(
            booking_id=booking_id,
            reason=reason,
            cancelled_by=cancelled_by
        )
        response = self.stub.CancelBooking(request)
        return response.success
    
    def stream_booking_status(self, booking_id: str, duration_sec: int = 10):
        request = booking_service_pb2.StreamBookingStatusRequest(booking_id=booking_id)
        
        print(f"Subscribing to status updates for {booking_id}")
        
        for update in self.stub.StreamBookingStatus(request):
            print(f"[UPDATE] {update.new_status}: {update.message}")
            if update.new_status in ["confirmed", "cancelled", "completed"]:
                break
    
    def batch_create_bookings(self, bookings: list):
        def generate_requests():
            for b in bookings:
                yield booking_service_pb2.CreateBookingRequest(
                    client_phone=b["phone"],
                    client_name=b.get("name", ""),
                    master_id=b["master_id"],
                    service_id=b["service_id"],
                    slot_time=b["slot_time"]
                )
        
        response = self.stub.BatchCreateBookings(generate_requests())
        return response


def run_client_demo():
    client = BookingServiceClient()
    
    print("=" * 50)
    print("gRPC Client Demo - Booking Service")
    print("=" * 50)
    
    booking_id, code = client.create_booking(
        client_phone="+375291234567",
        master_id="M-001",
        service_id="S-001",
        slot_time=(datetime.now() + timedelta(days=1)).isoformat(),
        client_name="Olga"
    )
    print(f"\nBooking created: {booking_id}, code: {code}")
    
    booking = client.get_booking(booking_id)
    print(f"Booking details: {booking}")
    
    def confirm():
        time.sleep(2)
        client.confirm_booking(booking_id, code)
    
    print("\nStarting status stream...")
    threading.Thread(target=confirm, daemon=True).start()
    client.stream_booking_status(booking_id)
    
    print("\nDemo completed!")


if __name__ == "__main__":
    run_client_demo()