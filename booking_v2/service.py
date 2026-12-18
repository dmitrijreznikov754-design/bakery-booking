"""Booking use cases. No input() / print() here."""

from booking_v2.models import SEAT_LIMITS, Booking, BookingRequest, SlotFullError
from booking_v2.storage import JsonBookingStorage
from booking_v2.strategies import calculate_total


class BookingService:
    def __init__(self, storage: JsonBookingStorage) -> None:
        self._storage = storage

    def quote(self, request: BookingRequest) -> int:
        return calculate_total(request)

    def book(self, request: BookingRequest) -> Booking:
        total = calculate_total(request)
        with self._storage.transaction() as bookings:
            self._ensure_seats(bookings, request)
            booking = Booking(id=len(bookings) + 1, request=request, total=total)
            bookings.append(booking)
        return booking

    @staticmethod
    def _ensure_seats(bookings: list[Booking], request: BookingRequest) -> None:
        limit = SEAT_LIMITS[request.kind]
        if limit is None:
            return
        taken = sum(
            b.request.guests
            for b in bookings
            if (b.request.date, b.request.hour, b.request.kind)
            == (request.date, request.hour, request.kind)
        )
        if taken + request.guests > limit:
            raise SlotFullError(f"Нет свободных мест: осталось {limit - taken}")
