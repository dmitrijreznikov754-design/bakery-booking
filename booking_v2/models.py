"""Domain models, constants and exceptions."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

MIN_GUESTS = 1
MAX_GUESTS = 10
OPEN_HOUR = 8
LAST_SLOT_HOUR = 20
PEAK_FIRST_HOUR = 18
GROUP_MIN_GUESTS = 6
GROUP_DISCOUNT_PERCENT = 5
PEAK_MARKUP_PERCENT = 125
DATE_FORMAT = "%Y-%m-%d"

MENU: dict[str, int] = {
    "latte": 1200,
    "croissant": 900,
    "cheesecake": 1500,
    "tea": 800,
    "espresso": 900,
}
PROMO_DISCOUNTS: dict[str, int] = {"STUDENT": 10, "COFFEE15": 15, "VIP20": 20}


class BookingError(ValueError):
    """Base class for all domain errors."""


class ValidationError(BookingError):
    """Request data is invalid."""


class SlotFullError(BookingError):
    """Not enough free seats in the requested slot."""


class StorageError(BookingError):
    """The storage file is unreadable."""


class BookingKind(StrEnum):
    TABLE = "table"
    TERRACE = "terrace"
    VIP = "vip"
    PREORDER = "preorder"

    @classmethod
    def parse(cls, value: str) -> "BookingKind":
        try:
            return cls(value)
        except ValueError as exc:
            raise ValidationError(f"Неизвестный тип брони: {value}") from exc


SEAT_LIMITS: dict[BookingKind, int | None] = {
    BookingKind.TABLE: 20,
    BookingKind.TERRACE: 12,
    BookingKind.VIP: 6,
    BookingKind.PREORDER: None,
}


@dataclass(frozen=True, slots=True)
class BookingRequest:
    name: str
    date: str
    hour: int
    kind: BookingKind
    guests: int
    items: tuple[str, ...] = ()
    promo: str = ""

    def __post_init__(self) -> None:
        self._check_name_and_date()
        self._check_numbers()
        self._check_catalog()

    def _check_name_and_date(self) -> None:
        if not self.name.strip():
            raise ValidationError("Укажите имя")
        try:
            datetime.strptime(self.date, DATE_FORMAT)
        except ValueError as exc:
            raise ValidationError("Дата должна быть в формате ГГГГ-ММ-ДД") from exc

    def _check_numbers(self) -> None:
        if not MIN_GUESTS <= self.guests <= MAX_GUESTS:
            raise ValidationError(f"Гостей должно быть от {MIN_GUESTS} до {MAX_GUESTS}")
        if not OPEN_HOUR <= self.hour <= LAST_SLOT_HOUR:
            raise ValidationError(f"Часы работы: с {OPEN_HOUR} до {LAST_SLOT_HOUR}")

    def _check_catalog(self) -> None:
        for item in self.items:
            if item not in MENU:
                raise ValidationError(f"Неизвестная позиция меню: {item}")
        if self.promo and self.promo not in PROMO_DISCOUNTS:
            raise ValidationError(f"Неизвестный промокод: {self.promo}")
        if self.kind is BookingKind.PREORDER and not self.items:
            raise ValidationError("Для предзаказа выберите позиции меню")


@dataclass(frozen=True, slots=True)
class Booking:
    id: int
    request: BookingRequest
    total: int

    def to_record(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.request.name,
            "date": self.request.date,
            "hour": self.request.hour,
            "kind": str(self.request.kind),
            "guests": self.request.guests,
            "items": list(self.request.items),
            "promo": self.request.promo,
            "total": self.total,
        }

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "Booking":
        request = BookingRequest(
            name=record["name"],
            date=record["date"],
            hour=record["hour"],
            kind=BookingKind(record["kind"]),
            guests=record["guests"],
            items=tuple(record["items"]),
            promo=record["promo"],
        )
        return cls(id=record["id"], request=request, total=record["total"])
