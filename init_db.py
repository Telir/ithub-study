import sqlite3
from datetime import date, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

FOLDER = Path(__file__).parent
DB_PATH = FOLDER / "my_app.db"

USERS = [
    ("Анна Белова", "anna@igroteka.ru", "Москва", "Дизайнер", "Собираю семейные игры, дома уже две полки."),
    ("Игорь Смирнов", "igor@igroteka.ru", "Москва", "Инженер", "Люблю долгие стратегии по выходным."),
    ("Демо Пользователь", "demo@igroteka.ru", "Химки", "Студент", "Беру игры для вечеров с друзьями."),
]
DEMO_PASSWORD = "demo1234"

CATEGORIES = ["Стратегия", "Для компании", "Семейная", "На ловкость", "Классика"]

GAMES = [
    (1, 3, "Каркассон", "Игроки по очереди выкладывают квадраты местности и строят города, дороги и поля. Правила объясняются за пять минут.", 2, 5, 45, 120, "carcassonne.svg"),
    (2, 1, "Колонизаторы", "Осваиваете остров: собираете ресурсы, торгуетесь с соседями, строите дороги и поселения.", 3, 4, 90, 150, "catan.svg"),
    (1, 2, "Кодовые имена", "Две команды ищут своих агентов по подсказкам из одного слова. Чем больше людей, тем веселее.", 4, 8, 20, 90, "codenames.svg"),
    (2, 2, "Имаджинариум", "Придумываете ассоциации к необычным картинкам и угадываете, что загадал ведущий.", 4, 7, 60, 110, "imaginarium.svg"),
    (1, 4, "Дженга", "Вытаскиваете бруски из башни и кладёте наверх. Проигрывает тот, на ком она упала.", 2, 8, 15, 70, "jenga.svg"),
    (2, 5, "Шахматы", "Деревянная доска 40 на 40 см и полный набор фигур в мягком чехле.", 2, 2, 60, 60, "chess.svg"),
    (1, 1, "Ticket to Ride", "Прокладываете железные дороги между городами Европы и мешаете соперникам занять перегоны.", 2, 5, 60, 160, "train.svg"),
    (2, 3, "Уно", "Быстрая карточная игра: сбросьте все карты раньше остальных и не забудьте крикнуть «Уно!».", 2, 10, 20, 50, "uno.svg"),
]

REVIEWS = [
    (1, 3, 5, "Разобрались за один вечер, играли всей семьёй."),
    (1, 2, 4, "Все детали на месте, коробка чистая."),
    (2, 3, 5, "Торговались до полуночи, возьмём ещё раз."),
    (3, 2, 5, "Лучшая игра для большой компании."),
    (5, 3, 4, "Шумно и весело, соседи пришли знакомиться."),
]


def create_database():
    DB_PATH.unlink(missing_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    print(f"Подключение к {DB_PATH.name} установлено")

    connection.executescript((FOLDER / "schema.sql").read_text(encoding="utf-8"))
    print("Таблицы созданы по schema.sql")

    password_hash = generate_password_hash(DEMO_PASSWORD)
    connection.executemany(
        "INSERT INTO users (name, email, password_hash, city, profession, about) VALUES (?, ?, ?, ?, ?, ?)",
        [(name, email, password_hash, city, profession, about) for name, email, city, profession, about in USERS],
    )
    connection.executemany("INSERT INTO categories (name) VALUES (?)", [(name,) for name in CATEGORIES])
    connection.executemany(
        """INSERT INTO games (owner_id, category_id, title, description, min_players, max_players,
                              minutes, price_per_day, image)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        GAMES,
    )
    today = date.today()
    connection.executemany(
        """INSERT INTO rentals (game_id, renter_id, start_date, end_date, total_price, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        [
            (1, 3, str(today - timedelta(days=20)), str(today - timedelta(days=18)), 360, "returned"),
            (2, 3, str(today - timedelta(days=1)), str(today + timedelta(days=2)), 600, "active"),
        ],
    )
    connection.executemany("INSERT INTO reviews (game_id, user_id, rating, text) VALUES (?, ?, ?, ?)", REVIEWS)
    connection.commit()

    for table in ("users", "categories", "games", "rentals", "reviews"):
        count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count}")
    connection.close()
    print("База готова, соединение закрыто")


if __name__ == "__main__":
    create_database()
