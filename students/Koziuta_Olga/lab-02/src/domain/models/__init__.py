"""Domain models for Booking Service."""
from .booking import Booking
from .slot import Slot
from .master import Master

__all__ = ["Booking", "Slot", "Master"]