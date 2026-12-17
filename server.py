import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class Customer:
    def __init__(self, name: str, age: int):
        self.name = name.strip() or "Покупець"
        self.age = max(0, int(age))

    def is_adult(self) -> bool:
        return self.age >= 18

    def can_buy_age_restricted(self, min_age: int) -> bool:
        if min_age >= 18 and not self.is_adult():
            return False
        return True

    def get_discount_percent(self) -> float:
        return 0.0

    def get_status_label(self) -> str:
        return "Звичайний покупець"


class VIPCustomer(Customer):
    def __init__(self, name: str, age: int, vip_discount: float = 15.0):
        super().__init__(name, age)
        self.vip_discount = max(0.0, min(50.0, float(vip_discount)))

    def get_discount_percent(self) -> float:
        return self.vip_discount

    def get_status_label(self) -> str:
        return f"VIP-клієнт (-{self.vip_discount:.0f}%)"


class BoardGame:
    def __init__(self, game_id: str, title: str, price: float, stock: int, min_age: int):
        self.id = game_id
        self.title = title
        self.price = float(price)
        self.stock = int(stock)
        self.min_age = int(min_age)

    def is_suitable_for_age(self, age: int) -> bool:
        return max(0, age) >= self.min_age


class BoardGameStore:
    def __init__(self):
        self.catalog: dict[str, BoardGame] = {}
        self.promos: dict[str, float] = {
            "DICE10": 10.0,
            "VIP20": 20.0,
        }

    def add_game(self, game: BoardGame) -> None:
        self.catalog[game.id] = game

    def process_order(self, game_id: str, customer: Customer, quantity: int, promo_code: str = "") -> dict:
        game = self.catalog.get(game_id)
        if not game:
            return {"ok": False, "message": "Гру не знайдено в каталозі."}

        quantity = max(1, int(quantity))

        if not customer.can_buy_age_restricted(game.min_age):
            return {
                "ok": False,
                "message": f"Покупка заборонена: гра '{game.title}' має обмеження {game.min_age}+, а покупцю {customer.age} р.",
            }

        if game.stock < quantity:
            return {
                "ok": False,
                "message": f"Недостатньо товару '{game.title}' на складі (доступно: {game.stock} шт.).",
            }

        warning = None
        if not game.is_suitable_for_age(customer.age):
            warning = f"Рекомендований вік гри {game.min_age}+, але покупцю {customer.age} р."

        total = game.price * quantity
        customer_discount = customer.get_discount_percent()
        if customer_discount > 0:
            total -= total * (customer_discount / 100.0)

        code_upper = promo_code.strip().upper()
        applied_promo = None
        if code_upper:
            if code_upper in self.promos:
                promo_percent = self.promos[code_upper]
                total -= total * (promo_percent / 100.0)
                applied_promo = f"{code_upper} (-{promo_percent:.0f}%)"
            else:
                extra = f"Промокод '{code_upper}' не знайдено."
                warning = f"{warning} {extra}".strip() if warning else extra

        game.stock -= quantity
        final_price = round(total, 2)

        return {
            "ok": True,
            "message": "Замовлення оформлено успішно.",
            "warning": warning,
            "receipt": {
                "game": game.title,
                "quantity": quantity,
                "customer": customer.name,
                "status": customer.get_status_label(),
                "promo": applied_promo,
                "remaining_stock": game.stock,
                "final_price_uah": final_price,
            },
        }


def create_store() -> BoardGameStore:
    store = BoardGameStore()
    store.add_game(BoardGame("carcassonne", "Каркасон", 950.0, 4, 7))
    store.add_game(BoardGame("nemesis", "Немезида", 3800.0, 2, 14))
    store.add_game(BoardGame("adult_game", "Нічна зміна", 1400.0, 3, 18))
    return store


STORE = create_store()
BASE_DIR = Path(__file__).resolve().parent


class StoreHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, filename: str, content_type: str) -> None:
        filepath = BASE_DIR / filename
        if not filepath.exists():
            self.send_error(404, "File not found")
            return
        data = filepath.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_file("index.html", "text/html; charset=utf-8")
        elif self.path == "/app.js":
            self._send_file("app.js", "application/javascript; charset=utf-8")
        else:
            self.send_error(404, "Not found")

    def do_POST(self) -> None:
        if self.path != "/api/order":
            self._send_json({"ok": False, "message": "Невідомий маршрут"}, status=404)
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        data = json.loads(raw_body or "{}")

        game_id = str(data.get("game", "carcassonne"))
        name = str(data.get("customer_name", "Гість"))
        age = int(data.get("customer_age", 18))
        customer_type = str(data.get("customer_type", "regular"))
        quantity = int(data.get("quantity", 1))
        promo_code = str(data.get("promo_code", ""))

        customer = (
            VIPCustomer(name or "VIP-клієнт", age, 15.0)
            if customer_type == "vip"
            else Customer(name or "Звичайний покупець", age)
        )

        result = STORE.process_order(game_id, customer, quantity, promo_code)
        self._send_json(result, status=200)

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    server = HTTPServer(("127.0.0.1", 8000), StoreHandler)
    print("Сервер запущено: http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер зупинено.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
