"""Unit tests: tariffs, peak hours, discounts and validation of price inputs."""

import pytest


def test_table_base_price(api):
    assert api.price("table", 2, 12) == 1000


@pytest.mark.parametrize(
    ("kind", "expected"),
    [("table", 500), ("terrace", 700), ("vip", 1500), ("preorder", 0)],
)
def test_tariff_per_kind_for_one_guest(api, kind, expected):
    assert api.price(kind, 1, 10, ["tea"] if kind == "preorder" else []) == expected + (
        800 if kind == "preorder" else 0
    )


@pytest.mark.parametrize(("hour", "expected"), [(17, 1000), (18, 1250), (20, 1250)])
def test_peak_markup_starts_at_18(api, hour, expected):
    assert api.price("table", 2, hour) == expected


def test_menu_items_are_added(api):
    assert api.price("table", 1, 10, ["latte", "croissant"]) == 500 + 1200 + 900


@pytest.mark.parametrize(("guests", "expected"), [(5, 2500), (6, 2850)])
def test_group_discount_boundary_at_six_guests(api, guests, expected):
    assert api.price("table", guests, 10) == expected


@pytest.mark.parametrize(
    ("promo", "expected"), [("", 1000), ("STUDENT", 900), ("COFFEE15", 850), ("VIP20", 800)]
)
def test_promo_codes(api, promo, expected):
    assert api.price("table", 2, 10, promo=promo) == expected


def test_group_and_promo_discounts_stack(api):
    assert api.price("table", 6, 10, promo="VIP20") == 2250


@pytest.mark.parametrize("hour", [8, 20])
def test_working_hours_boundaries_are_valid(api, hour):
    assert api.price("table", 1, hour) > 0


@pytest.mark.parametrize("hour", [7, 21])
def test_hour_outside_working_time_is_rejected(api, hour):
    with pytest.raises(ValueError, match="Часы работы"):
        api.price("table", 1, hour)


@pytest.mark.parametrize("guests", [0, 11])
def test_guests_out_of_range_are_rejected(api, guests):
    with pytest.raises(ValueError, match="Гостей"):
        api.price("table", guests, 12)


@pytest.mark.parametrize(
    ("kind", "items", "promo"),
    [("garden", [], ""), ("table", ["pizza"], ""), ("table", [], "FREE100")],
)
def test_unknown_kind_item_or_promo_is_rejected(api, kind, items, promo):
    with pytest.raises(ValueError, match="Неизвестн"):
        api.price(kind, 2, 12, items, promo)
