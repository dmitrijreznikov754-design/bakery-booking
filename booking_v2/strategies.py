"""Pricing strategies: tariffs per booking kind and discount rules."""

from dataclasses import dataclass
from typing import Protocol

from booking_v2.models import (
    GROUP_DISCOUNT_PERCENT,
    GROUP_MIN_GUESTS,
    MENU,
    PEAK_FIRST_HOUR,
    PEAK_MARKUP_PERCENT,
    PROMO_DISCOUNTS,
    BookingKind,
    BookingRequest,
)


class TariffStrategy(Protocol):
    def base_price(self, guests: int) -> int: ...


@dataclass(frozen=True, slots=True)
class PerGuestTariff:
    rate: int

    def base_price(self, guests: int) -> int:
        return self.rate * guests


@dataclass(frozen=True, slots=True)
class FreeTariff:
    def base_price(self, guests: int) -> int:
        return 0


TARIFFS: dict[BookingKind, TariffStrategy] = {
    BookingKind.TABLE: PerGuestTariff(500),
    BookingKind.TERRACE: PerGuestTariff(700),
    BookingKind.VIP: PerGuestTariff(1500),
    BookingKind.PREORDER: FreeTariff(),
}


class DiscountStrategy(Protocol):
    def percent(self, request: BookingRequest) -> int: ...


class GroupDiscount:
    def percent(self, request: BookingRequest) -> int:
        return GROUP_DISCOUNT_PERCENT if request.guests >= GROUP_MIN_GUESTS else 0


class PromoDiscount:
    def percent(self, request: BookingRequest) -> int:
        return PROMO_DISCOUNTS.get(request.promo, 0)


DISCOUNTS: tuple[DiscountStrategy, ...] = (GroupDiscount(), PromoDiscount())


def calculate_total(request: BookingRequest) -> int:
    """Return the final price in tenge for a validated request."""
    base = TARIFFS[request.kind].base_price(request.guests)
    if request.hour >= PEAK_FIRST_HOUR:
        base = base * PEAK_MARKUP_PERCENT // 100
    subtotal = base + sum(MENU[item] for item in request.items)
    discount = sum(rule.percent(request) for rule in DISCOUNTS)
    return subtotal * (100 - discount) // 100
