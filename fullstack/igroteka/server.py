import secrets
from datetime import date
from functools import wraps
from pathlib import Path

from flask import Flask, g, jsonify, request
from itsdangerous import BadSignature, URLSafeSerializer
from werkzeug.security import check_password_hash, generate_password_hash

import database

FOLDER = Path(__file__).parent
KEY_FILE = FOLDER / "secret.key"
if not KEY_FILE.exists():
    KEY_FILE.write_text(secrets.token_hex(32))

app = Flask(__name__, static_folder="public", static_url_path="")
app.json.ensure_ascii = False
app.json.sort_keys = False
tokens = URLSafeSerializer(KEY_FILE.read_text())


class ApiError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


@app.errorhandler(ApiError)
def send_error(error):
    return jsonify(error=error.message), error.status


@app.after_request
def allow_other_port(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE"
    return response


def login_required(handler):
    @wraps(handler)
    def wrapper(*args, **kwargs):
        try:
            user_id = tokens.loads(request.headers.get("Authorization", ""))
        except BadSignature:
            raise ApiError(401, "Войдите в аккаунт")
        g.user = database.get_profile(user_id)
        if g.user is None:
            raise ApiError(401, "Войдите в аккаунт")
        return handler(*args, **kwargs)

    return wrapper


def read_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "Ожидается JSON-объект")
    return data


def read_text(data, field, label, limit=100, required=True):
    value = str(data.get(field) or "").strip()
    if required and not value:
        raise ApiError(400, f"Заполните поле «{label}»")
    if len(value) > limit:
        raise ApiError(400, f"Поле «{label}» длиннее {limit} символов")
    return value


def read_number(data, field, label, low, high):
    try:
        value = int(data.get(field))
    except (TypeError, ValueError):
        raise ApiError(400, f"Поле «{label}» должно быть числом")
    if not low <= value <= high:
        raise ApiError(400, f"Поле «{label}»: от {low} до {high}")
    return value


def read_date(data, field, label):
    try:
        return date.fromisoformat(data.get(field))
    except (TypeError, ValueError):
        raise ApiError(400, f"Укажите дату «{label}»")


def read_game():
    data = read_json()
    game = {
        "title": read_text(data, "title", "Название"),
        "description": read_text(data, "description", "Описание", limit=1000),
        "category_id": read_number(data, "category_id", "Жанр", 1, 10_000),
        "min_players": read_number(data, "min_players", "Игроков от", 1, 20),
        "max_players": read_number(data, "max_players", "Игроков до", 1, 20),
        "minutes": read_number(data, "minutes", "Минут на партию", 5, 600),
        "price_per_day": read_number(data, "price_per_day", "Цена за сутки", 1, 10_000),
        "image": read_text(data, "image", "Обложка"),
    }
    if game["max_players"] < game["min_players"]:
        raise ApiError(400, "«Игроков до» не может быть меньше, чем «Игроков от»")
    if game["category_id"] not in {category["id"] for category in database.get_categories()}:
        raise ApiError(400, "Такого жанра нет")
    if game["image"] not in {file.name for file in (FOLDER / "public" / "images").iterdir()}:
        raise ApiError(400, "Такой обложки нет")
    return game


def find_game(game_id):
    game = database.get_game(game_id)
    if game is None:
        raise ApiError(404, "Игра не найдена")
    return game


def find_own_game(game_id):
    game = find_game(game_id)
    if game["owner_id"] != g.user["id"]:
        raise ApiError(403, "Менять игру может только владелец")
    return game


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/register")
def register():
    data = read_json()
    name = read_text(data, "name", "Имя")
    email = read_text(data, "email", "Почта").lower()
    password = str(data.get("password") or "")
    if "@" not in email:
        raise ApiError(400, "Неверный адрес почты")
    if len(password) < 6:
        raise ApiError(400, "Пароль короче 6 символов")
    user_id = database.create_user(name, email, generate_password_hash(password))
    if user_id is None:
        raise ApiError(409, "Эта почта уже зарегистрирована")
    return jsonify(token=tokens.dumps(user_id), user=database.get_profile(user_id)), 201


@app.post("/api/login")
def login():
    data = read_json()
    user = database.get_user_by_email(str(data.get("email") or "").strip().lower())
    if user is None or not check_password_hash(user["password_hash"], str(data.get("password") or "")):
        raise ApiError(401, "Неверная почта или пароль")
    return jsonify(token=tokens.dumps(user["id"]), user=database.get_profile(user["id"]))


@app.get("/api/profile")
@login_required
def get_profile():
    return jsonify(g.user)


@app.put("/api/profile")
@login_required
def update_profile():
    data = {**g.user, **read_json()}
    database.update_profile(
        g.user["id"],
        read_text(data, "city", "Город", required=False),
        read_text(data, "profession", "Профессия", required=False),
        read_text(data, "about", "Обо мне", limit=500, required=False),
    )
    return jsonify(database.get_profile(g.user["id"]))


@app.get("/api/categories")
def get_categories():
    return jsonify(database.get_categories())


@app.get("/api/games")
def get_games():
    args = request.args
    return jsonify(database.get_games(
        search=args.get("search", "").strip(),
        category_id=args.get("category", type=int),
        players=args.get("players", type=int),
        owner_id=args.get("owner", type=int),
    ))


@app.get("/api/games/<int:game_id>")
def get_game(game_id):
    return jsonify({**find_game(game_id), "reviews": database.get_reviews(game_id)})


@app.post("/api/games")
@login_required
def create_game():
    game_id = database.create_game(g.user["id"], read_game())
    return jsonify(database.get_game(game_id)), 201


@app.put("/api/games/<int:game_id>")
@login_required
def update_game(game_id):
    find_own_game(game_id)
    database.update_game(game_id, read_game())
    return jsonify(database.get_game(game_id))


@app.delete("/api/games/<int:game_id>")
@login_required
def delete_game(game_id):
    find_own_game(game_id)
    if database.has_active_rentals(game_id):
        raise ApiError(409, "Игра сейчас в аренде, удалить её нельзя")
    database.delete_game(game_id)
    return "", 204


@app.post("/api/games/<int:game_id>/reviews")
@login_required
def save_review(game_id):
    if find_game(game_id)["owner_id"] == g.user["id"]:
        raise ApiError(400, "Нельзя оставить отзыв о своей игре")
    data = read_json()
    database.save_review(
        game_id,
        g.user["id"],
        read_number(data, "rating", "Оценка", 1, 5),
        read_text(data, "text", "Отзыв", limit=500),
    )
    return jsonify(database.get_reviews(game_id)), 201


@app.get("/api/rentals")
@login_required
def get_rentals():
    return jsonify(database.get_rentals(g.user["id"]))


@app.post("/api/rentals")
@login_required
def create_rental():
    data = read_json()
    game = find_game(read_number(data, "game_id", "Игра", 1, 10**9))
    start = read_date(data, "start_date", "Начало")
    end = read_date(data, "end_date", "Конец")
    if game["owner_id"] == g.user["id"]:
        raise ApiError(400, "Это ваша игра")
    if start < date.today():
        raise ApiError(400, "Дата начала уже прошла")
    if end < start:
        raise ApiError(400, "Конец аренды раньше начала")
    days = (end - start).days + 1
    if days > 30:
        raise ApiError(400, "Аренда не дольше 30 суток")
    total_price = days * game["price_per_day"]
    rental_id = database.create_rental(game["id"], g.user["id"], str(start), str(end), total_price)
    if rental_id is None:
        raise ApiError(409, "На эти даты игра уже занята")
    return jsonify(id=rental_id, days=days, total_price=total_price), 201


@app.put("/api/rentals/<int:rental_id>")
@login_required
def return_rental(rental_id):
    if not database.return_rental(rental_id, g.user["id"]):
        raise ApiError(404, "Активная аренда не найдена")
    return jsonify(id=rental_id, status="returned")


@app.delete("/api/rentals/<int:rental_id>")
@login_required
def delete_rental(rental_id):
    if not database.delete_rental(rental_id, g.user["id"]):
        raise ApiError(404, "Аренда не найдена")
    return "", 204


if __name__ == "__main__":
    app.run(port=5000, debug=True)
