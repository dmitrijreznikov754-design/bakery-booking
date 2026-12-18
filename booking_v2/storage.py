"""JSON file storage with context managers."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from booking_v2.models import Booking, StorageError


class JsonBookingStorage:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> list[Booking]:
        if not self._path.exists():
            return []
        try:
            with self._path.open(encoding="utf-8") as handle:
                records = json.load(handle)
        except json.JSONDecodeError as exc:
            raise StorageError(f"Файл {self._path} повреждён") from exc
        return [Booking.from_record(record) for record in records]

    def save(self, bookings: list[Booking]) -> None:
        tmp_path = self._path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump([booking.to_record() for booking in bookings], handle, ensure_ascii=False)
        tmp_path.replace(self._path)

    @contextmanager
    def transaction(self) -> Iterator[list[Booking]]:
        """Yield bookings; save them only if the block finishes without errors."""
        bookings = self.load()
        yield bookings
        self.save(bookings)
