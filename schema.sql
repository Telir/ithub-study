-- ИгроТека: соседский прокат настольных игр

-- Пользователи: и владельцы игр, и арендаторы
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    city          TEXT NOT NULL DEFAULT '',
    profession    TEXT NOT NULL DEFAULT '',
    about         TEXT NOT NULL DEFAULT ''
);

-- Справочник жанров
CREATE TABLE categories (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Игры, которые владельцы сдают в прокат
CREATE TABLE games (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id      INTEGER NOT NULL,
    category_id   INTEGER NOT NULL,
    title         TEXT NOT NULL,
    description   TEXT NOT NULL,
    min_players   INTEGER NOT NULL CHECK (min_players > 0),
    max_players   INTEGER NOT NULL,
    minutes       INTEGER NOT NULL CHECK (minutes > 0),
    price_per_day INTEGER NOT NULL CHECK (price_per_day > 0),
    image         TEXT NOT NULL,
    CHECK (max_players >= min_players),
    FOREIGN KEY (owner_id) REFERENCES users (id),
    FOREIGN KEY (category_id) REFERENCES categories (id)
);

-- Аренды: кто, какую игру и на какие даты взял
CREATE TABLE rentals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id     INTEGER NOT NULL,
    renter_id   INTEGER NOT NULL,
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    total_price INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'returned')),
    CHECK (end_date >= start_date),
    FOREIGN KEY (game_id) REFERENCES games (id) ON DELETE CASCADE,
    FOREIGN KEY (renter_id) REFERENCES users (id)
);

-- Отзывы: один пользователь оставляет об игре один отзыв
CREATE TABLE reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id    INTEGER NOT NULL,
    user_id    INTEGER NOT NULL,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (date('now', 'localtime')),
    UNIQUE (game_id, user_id),
    FOREIGN KEY (game_id) REFERENCES games (id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users (id)
);
