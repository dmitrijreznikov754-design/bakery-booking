"""Shared fixtures: the same tests run against v1 (legacy) and v2 (if present)."""

import importlib
import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
IMPLEMENTATIONS = ["legacy"] + (["v2"] if importlib.util.find_spec("booking_v2") else [])
SERVER_COMMANDS: dict[str, list[str]] = {
    "legacy": ["booking_legacy.py", "--serve", "{port}"],
    "v2": ["-m", "booking_v2.web_app", "--port", "{port}"],
}


@dataclass
class Api:
    """Uniform facade over both implementations."""

    price: Callable[..., int]
    book: Callable[..., int]
    count: Callable[[], int]


@pytest.fixture(params=IMPLEMENTATIONS)
def impl_name(request: pytest.FixtureRequest) -> str:
    return str(request.param)


@pytest.fixture
def api(impl_name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Api:
    db_path = tmp_path / "bookings.json"

    def count() -> int:
        return len(json.loads(db_path.read_text(encoding="utf-8"))) if db_path.exists() else 0

    if impl_name == "legacy":
        legacy = importlib.import_module("booking_legacy")
        monkeypatch.setattr(legacy, "DB", str(db_path))

        def legacy_book(name, date, hour, kind, guests, items=(), promo="") -> int:
            return legacy.book_slot(name, date, hour, kind, guests, list(items), promo)["total"]

        return Api(
            price=lambda kind, guests, hour, items=(), promo="": legacy.calc_price(
                kind, guests, hour, list(items), promo
            ),
            book=legacy_book,
            count=count,
        )

    models = importlib.import_module("booking_v2.models")
    service_module = importlib.import_module("booking_v2.service")
    storage_module = importlib.import_module("booking_v2.storage")
    strategies = importlib.import_module("booking_v2.strategies")
    service = service_module.BookingService(storage_module.JsonBookingStorage(db_path))

    def make_request(name, date, hour, kind, guests, items=(), promo=""):
        return models.BookingRequest(
            name=name,
            date=date,
            hour=hour,
            kind=models.BookingKind.parse(kind),
            guests=guests,
            items=tuple(items),
            promo=promo,
        )

    def v2_price(kind, guests, hour, items=(), promo="") -> int:
        request = make_request("Тест", "2026-12-24", hour, kind, guests, items, promo)
        return strategies.calculate_total(request)

    def v2_book(name, date, hour, kind, guests, items=(), promo="") -> int:
        request = make_request(name, date, hour, kind, guests, items, promo)
        return service.book(request).total

    return Api(price=v2_price, book=v2_book, count=count)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def server_url(impl_name: str, tmp_path: Path) -> Iterator[str]:
    """Start the web app of the chosen implementation on a free port."""
    port = _free_port()
    args = [part.format(port=port) for part in SERVER_COMMANDS[impl_name]]
    env = {**os.environ, "BOOKING_DB": str(tmp_path / "bookings.json")}
    process = subprocess.Popen(
        [sys.executable, *args],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(url, timeout=0.5).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            pytest.fail("web server did not start")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=5)
