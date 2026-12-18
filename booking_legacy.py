# booking_legacy.py - v1: "works on my machine" booking service for a bakery/cafe.
# Intentionally messy legacy code. Do not copy.
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

DB = os.environ.get("BOOKING_DB", "bookings.json")


def calc_price(kind, guests, hour, items=[], promo=""):
    if guests < 1 or guests > 10:
        raise ValueError("Гостей должно быть от 1 до 10")
    if hour < 8 or hour > 20:
        raise ValueError("Часы работы: с 8 до 20")
    price = 0
    if kind == "table":
        price = 500 * guests
    elif kind == "terrace":
        price = 700 * guests
    elif kind == "vip":
        price = 1500 * guests
    elif kind == "preorder":
        price = 0
    else:
        raise ValueError("Неизвестный тип брони: " + str(kind))
    if hour >= 18 and hour <= 20:
        price = price * 125 // 100
    total = price
    for it in items:
        if it == "latte":
            total = total + 1200
        elif it == "croissant":
            total = total + 900
        elif it == "cheesecake":
            total = total + 1500
        elif it == "tea":
            total = total + 800
        elif it == "espresso":
            total = total + 900
        else:
            raise ValueError("Неизвестная позиция меню: " + str(it))
    disc = 0
    if guests >= 6:
        disc = disc + 5
    if promo == "STUDENT":
        disc = disc + 10
    elif promo == "COFFEE15":
        disc = disc + 15
    elif promo == "VIP20":
        disc = disc + 20
    elif promo != "":
        raise ValueError("Неизвестный промокод: " + promo)
    return total * (100 - disc) // 100


def load_db():
    try:
        f = open(DB)
        data = json.loads(f.read())
        f.close()
        return data
    except:
        return []


def save_db(data):
    f = open(DB, "w")
    f.write(json.dumps(data))
    f.close()


def book_slot(name, date, hour, kind, guests, items=[], promo=""):
    if name.strip() == "":
        raise ValueError("Укажите имя")
    time.strptime(date, "%Y-%m-%d")
    if kind == "preorder" and len(items) == 0:
        raise ValueError("Для предзаказа выберите позиции меню")
    total = calc_price(kind, guests, hour, items, promo)
    data = load_db()
    limit = 0
    if kind == "table":
        limit = 20
    elif kind == "terrace":
        limit = 12
    elif kind == "vip":
        limit = 6
    if limit > 0:
        taken = 0
        for b in data:
            if b["date"] == date and b["hour"] == hour and b["kind"] == kind:
                taken = taken + b["guests"]
        if taken + guests > limit:
            raise ValueError("Нет свободных мест: осталось " + str(limit - taken))
    rec = {"id": len(data) + 1, "name": name, "date": date, "hour": hour, "kind": kind,
           "guests": guests, "items": items, "promo": promo, "total": total}
    data.append(rec)
    save_db(data)
    return rec


def cli():
    name = input("Имя: ")
    date = input("Дата (ГГГГ-ММ-ДД): ")
    hour = int(input("Час (8-20): "))
    kind = input("Тип (table/terrace/vip/preorder): ")
    guests = int(input("Гостей: "))
    raw = input("Позиции через запятую: ")
    items = [x.strip() for x in raw.split(",") if x.strip() != ""]
    promo = input("Промокод: ")
    try:
        rec = book_slot(name, date, hour, kind, guests, items, promo)
        print("Бронь №" + str(rec["id"]) + " подтверждена. Итого: " + str(rec["total"]) + " ₸")
    except ValueError as e:
        print("Ошибка: " + str(e))


class H(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def page(self, msg):
        html = "<html><head><meta charset='utf-8'><title>Пекарня</title></head><body>"
        html = html + "<h1>Бронь в пекарне</h1>" + msg
        html = html + "<form method='post' action='/book'>"
        html = html + "<input id='name' name='name' placeholder='Имя'>"
        html = html + "<input id='date' name='date' placeholder='2026-12-24'>"
        html = html + "<input id='hour' name='hour' type='number' value='12'>"
        html = html + "<select id='kind' name='kind'><option>table</option><option>terrace</option>"
        html = html + "<option>vip</option><option>preorder</option></select>"
        html = html + "<input id='guests' name='guests' type='number' value='2'>"
        html = html + "<input id='items' name='items' placeholder='latte, croissant'>"
        html = html + "<input id='promo' name='promo' placeholder='Промокод'>"
        html = html + "<button type='submit'>Забронировать</button></form></body></html>"
        return html

    def reply(self, code, html):
        body = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            self.reply(200, self.page(""))
        else:
            self.reply(404, "not found")

    def do_POST(self):
        if self.path != "/book":
            self.reply(404, "not found")
            return
        n = int(self.headers.get("Content-Length", 0))
        f = parse_qs(self.rfile.read(n).decode("utf-8"))
        try:
            raw = f.get("items", [""])[0]
            items = [x.strip() for x in raw.split(",") if x.strip() != ""]
            rec = book_slot(f["name"][0], f["date"][0], int(f["hour"][0]), f["kind"][0],
                            int(f["guests"][0]), items, f.get("promo", [""])[0])
            msg = "<p id='result'>Бронь №" + str(rec["id"]) + " подтверждена. Итого: " + str(rec["total"]) + " ₸</p>"
            self.reply(200, self.page(msg))
        except Exception as e:
            self.reply(400, self.page("<p id='error'>" + str(e) + "</p>"))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--serve":
        HTTPServer(("127.0.0.1", int(sys.argv[2])), H).serve_forever()
    else:
        cli()
