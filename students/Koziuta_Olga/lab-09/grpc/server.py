"""gRPC Server for Booking Service."""

import grpc
from concurrent import futures
import uuid
import random
import threading
import time
from datetime import datetime
from typing import Dict, Set

import booking_service_pb2
import booking_service_pb2_grpc

bookings_db: Dict[str, dict] = {}
subscribers: Dict[str, Set] = {}


def publish_status_update(booking_id: str, old_status: str, new_status: str):
    if booking_id in subscribers:
        update = booking_service_pb2.BookingStatusUpdate(
            booking_id=booking_id,
            old_status=old_status,
            new_status=new_status,
            updated_at=datetime.now().isoformat(),
            message=f"Status changed from {old_status} to {new_status}"
        )
        for stream in list(subscribers[booking_id]):
            try:
                stream(update)
            except:
                pass


class BookingServicer(booking_service_pb2_grpc.BookingServiceServicer):
    
    def CreateBooking(self, request, context):
        booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
        confirmation_code = f"{random.randint(0, 999999):06d}"
        
        booking = {
            "id": booking_id,
            "client_phone": request.client_phone,
            "client_name": request.client_name,
            "master_id": request.master_id,
            "service_id": request.service_id,
            "slot_time": request.slot_time,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "confirmation_code": confirmation_code
        }
        
        bookings_db[booking_id] = booking
        publish_status_update(booking_id, "", "pending")
        
        return booking_service_pb2.CreateBookingResponse(
            booking_id=booking_id,
            status="pending",
            confirmation_code=confirmation_code
        )
    
    def GetBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        if not booking:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Booking {request.booking_id} not found")
            return booking_service_pb2.Booking()
        
        return booking_service_pb2.Booking(
            id=booking["id"],
            client_phone=booking["client_phone"],
            client_name=booking.get("client_name", ""),
            master_id=booking["master_id"],
            service_id=booking["service_id"],
            slot_time=booking["slot_time"],
            status=booking["status"],
            created_at=booking["created_at"],
            confirmed_at=booking.get("confirmed_at", "")
        )
    
    def ConfirmBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        if not booking:
            return booking_service_pb2.ConfirmBookingResponse(
                success=False,
                message="Booking not found"
            )
        
        if booking["confirmation_code"] != request.confirmation_code:
            return booking_service_pb2.ConfirmBookingResponse(
                success=False,
                message="Invalid confirmation code"
            )
        
        old_status = booking["status"]
        booking["status"] = "confirmed"
        booking["confirmed_at"] = datetime.now().isoformat()
        
        publish_status_update(request.booking_id, old_status, "confirmed")
        
        return booking_service_pb2.ConfirmBookingResponse(
            success=True,
            message="Booking confirmed"
        )
    
    def CancelBooking(self, request, context):
        booking = bookings_db.get(request.booking_id)
        if not booking:
            return booking_service_pb2.CancelBookingResponse(
                success=False,
                message="Booking not found"
            )
        
        if booking["status"] == "completed":
            return booking_service_pb2.CancelBookingResponse(
                success=False,
                message="Cannot cancel completed booking"
            )
        
        old_status = booking["status"]
        booking["status"] = "cancelled"
        booking["cancelled_reason"] = request.reason
        booking["cancelled_by"] = request.cancelled_by
        
        publish_status_update(request.booking_id, old_status, "cancelled")
        
        return booking_service_pb2.CancelBookingResponse(
            success=True,
            message="Booking cancelled"
        )
    
    def StreamBookingStatus(self, request, context):
        booking_id = request.booking_id
        
        if booking_id not in subscribers:
            subscribers[booking_id] = set()
        
        event_queue = []
        
        def send_update(update):
            event_queue.append(update)
        
        subscribers[booking_id].add(send_update)
        
        try:
            booking = bookings_db.get(booking_id)
            if booking:
                yield booking_service_pb2.BookingStatusUpdate(
                    booking_id=booking_id,
                    old_status="",
                    new_status=booking["status"],
                    updated_at=datetime.now().isoformat(),
                    message=f"Current status: {booking['status']}"
                )
            
            while context.is_active():
                if event_queue:
                    update = event_queue.pop(0)
                    yield update
                time.sleep(0.1)
        finally:
            subscribers[booking_id].discard(send_update)
            if not subscribers[booking_id]:
                del subscribers[booking_id]
    
    def BatchCreateBookings(self, request_iterator, context):
        total = 0
        succeeded = 0
        failed = 0
        booking_ids = []
        errors = []
        
        for request in request_iterator:
            total += 1
            try:
                booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
                confirmation_code = f"{random.randint(0, 999999):06d}"
                
                booking = {
                    "id": booking_id,
                    "client_phone": request.client_phone,
                    "client_name": request.client_name,
                    "master_id": request.master_id,
                    "service_id": request.service_id,
                    "slot_time": request.slot_time,
                    "status": "pending",
                    "created_at": datetime.now().isoformat(),
                    "confirmation_code": confirmation_code
                }
                
                bookings_db[booking_id] = booking
                succeeded += 1
                booking_ids.append(booking_id)
            except Exception as e:
                failed += 1
                errors.append(str(e))
        
        return booking_service_pb2.BatchCreateBookingsResponse(
            total=total,
            succeeded=succeeded,
            failed=failed,
            booking_ids=booking_ids,
            errors=errors
        )


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    booking_service_pb2_grpc.add_BookingServiceServicer_to_server(BookingServicer(), server)
    server.add_insecure_port('[::]:50051')
    server.start()
    print("=" * 50)
    print("gRPC Server started on port 50051")
    print("=" * 50)
    server.wait_for_termination()


if __name__ == "__main__":
    serve()