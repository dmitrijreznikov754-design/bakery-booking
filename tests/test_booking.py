"""Unit tests: booking flow, seat limits, persistence and input validation."""

import pytest

DATE = "2026-12-24"


def test_book_returns_total_and_persists(api):
    total = api.book("Айдар", DATE, 12, "table", 2, ["latte", "croissant"], "STUDENT")
    assert total == 2790
    assert api.count() == 1


def test_exact_fit_fills_vip_room(api):
    api.book("Айдар", DATE, 19, "vip", 4)
    api.book("Дана", DATE, 19, "vip", 2)
    assert api.count() == 2


def test_overbooking_is_rejected_and_not_saved(api):
    api.book("Айдар", DATE, 19, "vip", 4)
    with pytest.raises(ValueError, match="свободных мест"):
        api.book("Дана", DATE, 19, "vip", 3)
    assert api.count() == 1


def test_seat_limit_is_per_date_hour_and_kind(api):
    api.book("Айдар", DATE, 19, "vip", 6)
    api.book("Дана", DATE, 20, "vip", 6)
    api.book("Берик", "2026-12-25", 19, "vip", 6)
    assert api.count() == 3


def test_preorder_has_no_seat_limit(api):
    for _ in range(3):
        api.book("Айдар", DATE, 10, "preorder", 10, ["tea"])
    assert api.count() == 3


def test_preorder_requires_menu_items(api):
    with pytest.raises(ValueError, match="предзаказа"):
        api.book("Айдар", DATE, 10, "preorder", 1)
    assert api.count() == 0


@pytest.mark.parametrize(("name", "date"), [("  ", DATE), ("Айдар", "24.12.2026")])
def test_blank_name_or_bad_date_is_rejected(api, name, date):
    with pytest.raises(ValueError):
        api.book(name, date, 12, "table", 2)
    assert api.count() == 0
