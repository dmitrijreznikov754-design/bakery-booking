"""v2-only tests: context-manager storage guarantees."""

import pytest

pytest.importorskip("booking_v2")

from booking_v2.models import Booking, BookingKind, BookingRequest, StorageError  # noqa: E402
from booking_v2.storage import JsonBookingStorage  # noqa: E402


def make_booking() -> Booking:
    request = BookingRequest("Айдар", "2026-12-24", 12, BookingKind.TABLE, 2)
    return Booking(id=1, request=request, total=1000)


def test_transaction_saves_on_success(tmp_path):
    storage = JsonBookingStorage(tmp_path / "db.json")
    with storage.transaction() as bookings:
        bookings.append(make_booking())
    assert storage.load() == [make_booking()]


def test_transaction_rolls_back_on_error(tmp_path):
    storage = JsonBookingStorage(tmp_path / "db.json")
    with pytest.raises(RuntimeError), storage.transaction() as bookings:
        bookings.append(make_booking())
        raise RuntimeError("boom")
    assert storage.load() == []


def test_corrupted_file_raises_storage_error(tmp_path):
    path = tmp_path / "db.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(StorageError):
        JsonBookingStorage(path).load()
