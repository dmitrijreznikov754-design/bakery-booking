"""Entry point: minimal HTML form served by the standard library."""

import argparse
import os
from collections.abc import Mapping, Sequence
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

from booking_v2.models import Booking, BookingError, BookingKind, BookingRequest, ValidationError
from booking_v2.service import BookingService
from booking_v2.storage import JsonBookingStorage

PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Пекарня</title></head>
<body>
<h1>Бронь в пекарне</h1>
{message}
<form method="post" action="/book">
  <input id="name" name="name" placeholder="Имя">
  <input id="date" name="date" placeholder="2026-12-24">
  <input id="hour" name="hour" type="number" value="12">
  <select id="kind" name="kind">{options}</select>
  <input id="guests" name="guests" type="number" value="2">
  <input id="items" name="items" placeholder="latte, croissant">
  <input id="promo" name="promo" placeholder="Промокод">
  <button type="submit">Забронировать</button>
</form>
</body></html>
"""


def render_page(message: str = "") -> str:
    options = "".join(f"<option>{kind.value}</option>" for kind in BookingKind)
    return PAGE.format(message=message, options=options)


def render_success(booking: Booking) -> str:
    text = f"Бронь №{booking.id} подтверждена. Итого: {booking.total} ₸"
    return render_page(f'<p id="result">{escape(text)}</p>')


def render_error(message: str) -> str:
    return render_page(f'<p id="error">{escape(message)}</p>')


def parse_int(raw: str, label: str) -> int:
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationError(f"{label}: нужно целое число") from exc


def parse_form(fields: Mapping[str, str]) -> BookingRequest:
    kind = BookingKind.parse(fields.get("kind", ""))
    items = tuple(part.strip() for part in fields.get("items", "").split(",") if part.strip())
    return BookingRequest(
        name=fields.get("name", ""),
        date=fields.get("date", ""),
        hour=parse_int(fields.get("hour", ""), "Час"),
        kind=kind,
        guests=parse_int(fields.get("guests", ""), "Гостей"),
        items=items,
        promo=fields.get("promo", "").strip(),
    )


class BookingHandler(BaseHTTPRequestHandler):
    service: BookingService

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send(self, status: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, render_page())
        else:
            self._send(404, "not found")

    def do_POST(self) -> None:
        if self.path != "/book":
            self._send(404, "not found")
            return
        length = int(self.headers.get("Content-Length", 0))
        parsed = parse_qs(self.rfile.read(length).decode("utf-8"))
        fields = {key: values[0] for key, values in parsed.items()}
        try:
            booking = self.service.book(parse_form(fields))
        except BookingError as exc:
            self._send(400, render_error(str(exc)))
        else:
            self._send(200, render_success(booking))


def make_handler(service: BookingService) -> type[BookingHandler]:
    return type("BoundBookingHandler", (BookingHandler,), {"service": service})


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Bakery booking web app")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default=os.environ.get("BOOKING_DB", "bookings.json"))
    args = parser.parse_args(argv)
    service = BookingService(JsonBookingStorage(Path(args.db)))
    HTTPServer(("127.0.0.1", args.port), make_handler(service)).serve_forever()


if __name__ == "__main__":
    main()
