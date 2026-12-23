import json
from pathlib import Path
from urllib.parse import unquote

from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash

DATA = Path(__file__).parent / "data"
PROFILE_FIELDS = ("city", "profession", "about")

app = Flask(__name__, static_folder="public", static_url_path="")
app.json.ensure_ascii = False


def read_file(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def write_file(name, data):
    (DATA / name).write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")


def find_user(users, account):
    for user in users:
        if user["email"] == account["email"] and check_password_hash(user["password_hash"], account["password"]):
            return user
    return None


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/greet")
def greet():
    return f"Привет, {request.args.get('name', 'гость')}!", {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/test")
def test():
    query = unquote(request.query_string.decode())
    address = f"{request.path}?{query}" if query else request.path
    return f"Вы отправили GET-запрос на адрес {address}.", {"Content-Type": "text/plain; charset=utf-8"}


@app.post("/echo")
def echo():
    return f"Вы отправили данные: {request.get_data(as_text=True)}", {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/api/games")
def get_games():
    return jsonify(read_file("games.json"))


@app.post("/api/login")
def login():
    user = find_user(read_file("users.json"), request.get_json())
    if user is None:
        return jsonify(error="неверная почта или пароль"), 401
    return jsonify({field: user[field] for field in ("name", "email", *PROFILE_FIELDS)})


@app.put("/api/profile")
def update_profile():
    data = request.get_json()
    users = read_file("users.json")
    user = find_user(users, data)
    if user is None:
        return jsonify(error="войдите в аккаунт"), 401
    user.update({field: data[field] for field in PROFILE_FIELDS})
    write_file("users.json", users)
    return jsonify(status="ok")


if __name__ == "__main__":
    app.run(port=3000, debug=True)
