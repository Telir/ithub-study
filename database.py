import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "my_app.db"

GAME_FIELDS = (
    "category_id", "title", "description", "min_players", "max_players", "minutes", "price_per_day", "image",
)

SELECT_GAMES = """
    SELECT games.*, categories.name AS category, users.name AS owner, users.city AS city,
           (SELECT ROUND(AVG(rating), 1) FROM reviews WHERE game_id = games.id) AS rating,
           (SELECT COUNT(*) FROM reviews WHERE game_id = games.id) AS reviews_count,
           (SELECT MAX(end_date) FROM rentals
             WHERE game_id = games.id AND status = 'active'
               AND date('now', 'localtime') BETWEEN start_date AND end_date) AS busy_until
      FROM games
      JOIN categories ON categories.id = games.category_id
      JOIN users ON users.id = games.owner_id
"""


@contextmanager
def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    # Встроенная LOWER в SQLite понимает только латиницу, поэтому поиск по-русски идёт через Python
    connection.create_function("LOWER", 1, str.lower)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def fetch_all(sql, params=()):
    with connect() as connection:
        return [dict(row) for row in connection.execute(sql, params)]


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    with connect() as connection:
        return connection.execute(sql, params)


def get_categories():
    return fetch_all("SELECT id, name FROM categories ORDER BY name")


def get_games(search="", category_id=None, players=None, owner_id=None):
    conditions, params = ["1 = 1"], []
    if search:
        conditions.append("LOWER(games.title) LIKE ?")
        params.append(f"%{search.lower()}%")
    if category_id:
        conditions.append("games.category_id = ?")
        params.append(category_id)
    if players:
        conditions.append("? BETWEEN games.min_players AND games.max_players")
        params.append(players)
    if owner_id:
        conditions.append("games.owner_id = ?")
        params.append(owner_id)
    return fetch_all(f"{SELECT_GAMES} WHERE {' AND '.join(conditions)} ORDER BY games.id DESC", params)


def get_game(game_id):
    return fetch_one(f"{SELECT_GAMES} WHERE games.id = ?", (game_id,))


def create_game(owner_id, game):
    values = [game[field] for field in GAME_FIELDS]
    sql = f"INSERT INTO games (owner_id, {', '.join(GAME_FIELDS)}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
    return execute(sql, [owner_id, *values]).lastrowid


def update_game(game_id, game):
    values = [game[field] for field in GAME_FIELDS]
    assignments = ", ".join(f"{field} = ?" for field in GAME_FIELDS)
    return execute(f"UPDATE games SET {assignments} WHERE id = ?", [*values, game_id]).rowcount


def delete_game(game_id):
    return execute("DELETE FROM games WHERE id = ?", (game_id,)).rowcount


def has_active_rentals(game_id):
    sql = "SELECT 1 FROM rentals WHERE game_id = ? AND status = 'active' AND end_date >= date('now', 'localtime')"
    return fetch_one(sql, (game_id,)) is not None


def get_reviews(game_id):
    return fetch_all(
        """SELECT reviews.rating, reviews.text, reviews.created_at, users.name AS author
             FROM reviews
             JOIN users ON users.id = reviews.user_id
            WHERE reviews.game_id = ?
            ORDER BY reviews.id DESC""",
        (game_id,),
    )


def save_review(game_id, user_id, rating, text):
    execute(
        """INSERT INTO reviews (game_id, user_id, rating, text) VALUES (?, ?, ?, ?)
           ON CONFLICT (game_id, user_id) DO UPDATE SET rating = excluded.rating, text = excluded.text""",
        (game_id, user_id, rating, text),
    )


def get_rentals(renter_id):
    return fetch_all(
        """SELECT rentals.id, rentals.game_id, rentals.start_date, rentals.end_date, rentals.total_price,
                  rentals.status, games.title, games.image, users.name AS owner, users.city AS city
             FROM rentals
             JOIN games ON games.id = rentals.game_id
             JOIN users ON users.id = games.owner_id
            WHERE rentals.renter_id = ?
            ORDER BY rentals.status, rentals.start_date DESC""",
        (renter_id,),
    )


def create_rental(game_id, renter_id, start_date, end_date, total_price):
    with connect() as connection:
        # Блокируем запись до проверки дат, иначе двое займут одну игру одновременно
        connection.execute("BEGIN IMMEDIATE")
        busy = connection.execute(
            """SELECT 1 FROM rentals
                WHERE game_id = ? AND status = 'active' AND start_date <= ? AND end_date >= ?""",
            (game_id, end_date, start_date),
        ).fetchone()
        if busy:
            return None
        return connection.execute(
            """INSERT INTO rentals (game_id, renter_id, start_date, end_date, total_price)
               VALUES (?, ?, ?, ?, ?)""",
            (game_id, renter_id, start_date, end_date, total_price),
        ).lastrowid


def return_rental(rental_id, renter_id):
    sql = "UPDATE rentals SET status = 'returned' WHERE id = ? AND renter_id = ? AND status = 'active'"
    return execute(sql, (rental_id, renter_id)).rowcount


def delete_rental(rental_id, renter_id):
    return execute("DELETE FROM rentals WHERE id = ? AND renter_id = ?", (rental_id, renter_id)).rowcount


def create_user(name, email, password_hash):
    try:
        sql = "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)"
        return execute(sql, (name, email, password_hash)).lastrowid
    except sqlite3.IntegrityError:
        return None


def get_user_by_email(email):
    return fetch_one("SELECT * FROM users WHERE email = ?", (email,))


def get_profile(user_id):
    return fetch_one("SELECT id, name, email, city, profession, about FROM users WHERE id = ?", (user_id,))


def update_profile(user_id, city, profession, about):
    execute("UPDATE users SET city = ?, profession = ?, about = ? WHERE id = ?", (city, profession, about, user_id))
