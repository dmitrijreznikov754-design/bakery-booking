"""E2E tests (Playwright). Run: playwright install chromium && pytest -m e2e."""

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def fill_form(page: Page, **fields: str) -> None:
    defaults = {
        "name": "Айдар",
        "date": "2026-12-24",
        "hour": "12",
        "kind": "table",
        "guests": "2",
        "items": "",
        "promo": "",
    }
    values = {**defaults, **fields}
    for field in ("name", "date", "hour", "guests", "items", "promo"):
        page.fill(f"#{field}", values[field])
    page.select_option("#kind", values["kind"])
    page.click("button[type=submit]")


def test_successful_booking_shows_total(page: Page, server_url: str) -> None:
    page.goto(server_url)
    fill_form(page, items="latte, croissant", promo="STUDENT")
    expect(page.locator("#result")).to_contain_text("Итого: 2790 ₸")


def test_full_vip_room_shows_error(page: Page, server_url: str) -> None:
    page.goto(server_url)
    fill_form(page, kind="vip", hour="19", guests="4")
    expect(page.locator("#result")).to_be_visible()
    fill_form(page, kind="vip", hour="19", guests="3")
    expect(page.locator("#error")).to_contain_text("Нет свободных мест")
