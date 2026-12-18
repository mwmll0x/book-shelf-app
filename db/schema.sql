-- Схема базы данных «Книжная полка» (SQLite).
-- Таблицы соответствуют информационной схеме из draw.io.
-- Файл выполняется при каждом запуске сервера: IF NOT EXISTS не трогает уже созданные таблицы.

-- Пользователи
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL            -- пароль хранится только в виде хеша
);

-- Авторы
CREATE TABLE IF NOT EXISTS authors (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Книги (общий каталог: одна и та же книга у многих пользователей хранится один раз)
CREATE TABLE IF NOT EXISTS books (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    author_id INTEGER NOT NULL REFERENCES authors(id),
    title     TEXT NOT NULL,
    pages     INTEGER,                      -- количество страниц (необязательно)
    UNIQUE (author_id, title)
);

-- Жанры
CREATE TABLE IF NOT EXISTS genres (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Жанры книги (связь «многие ко многим»: у книги несколько жанров)
CREATE TABLE IF NOT EXISTS book_genres (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id  INTEGER NOT NULL REFERENCES books(id)  ON DELETE CASCADE,
    genre_id INTEGER NOT NULL REFERENCES genres(id) ON DELETE CASCADE,
    UNIQUE (book_id, genre_id)
);

-- Статусы книги
CREATE TABLE IF NOT EXISTS statuses (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

-- Книга пользователя (связь «многие ко многим»: полка пользователя со статусом, оценкой и заметкой)
CREATE TABLE IF NOT EXISTS user_books (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    book_id   INTEGER NOT NULL REFERENCES books(id),
    status_id INTEGER NOT NULL REFERENCES statuses(id),
    rating    INTEGER CHECK (rating IS NULL OR rating BETWEEN 1 AND 5),
    note      TEXT NOT NULL DEFAULT '',
    UNIQUE (user_id, book_id)
);

-- Начальные данные
INSERT OR IGNORE INTO statuses (id, name) VALUES
    (1, 'Хочу прочитать'),
    (2, 'Читаю'),
    (3, 'Прочитано');

INSERT OR IGNORE INTO genres (name) VALUES
    ('Роман'), ('Классика'), ('Фантастика'), ('Фэнтези'), ('Детектив'), ('Научпоп');
