# API «Книжной полки»: регистрация, вход, книги пользователя.
# Все эндпоинты начинаются с /api (см. url_prefix ниже). Файл подключается в app.py.
import os
import sqlite3
from functools import wraps

from flask import Blueprint, request, g, jsonify
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash

# Сервер лежит в папке py, а остальные папки проекта (db, html, css, js) — на уровень выше
ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATABASE = os.path.join(ROOT_DIR, "db", "bookshelf.db")   # файл базы данных SQLite
SCHEMA = os.path.join(ROOT_DIR, "db", "schema.sql")       # SQL-схема: из неё создаются таблицы

# Секретный ключ нужен, чтобы подписывать «пропуска» (токены) вошедших пользователей
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
tokens = URLSafeTimedSerializer(SECRET_KEY)
TOKEN_LIFETIME = 7 * 24 * 3600   # пропуск действует 7 дней

# Статусы книги: код для сайта -> номер в таблице statuses (см. db/schema.sql)
STATUS_IDS = {"want": 1, "reading": 2, "done": 3}
STATUS_CODES = {number: code for code, number in STATUS_IDS.items()}

# Группа эндпоинтов: все адреса ниже получают приставку /api
bp = Blueprint("api", __name__, url_prefix="/api")


# ---------------------------------------------------------------
# База данных
# ---------------------------------------------------------------
def get_db():
    """Открывает соединение с базой данных."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row            # к колонкам можно обращаться по названию
    conn.execute("PRAGMA foreign_keys = ON")  # проверять связи между таблицами
    return conn


def init_db():
    """Создаёт таблицы из db/schema.sql, если их ещё нет."""
    with open(SCHEMA, encoding="utf-8") as f:
        script = f.read()
    conn = get_db()
    conn.executescript(script)
    conn.commit()
    conn.close()


# Запрос, который собирает книгу пользователя из нескольких таблиц
BOOK_SELECT = """
    SELECT ub.id, b.title, a.name AS author, ub.status_id, ub.rating, ub.note,
           (SELECT GROUP_CONCAT(name, '|')
            FROM (SELECT g.name FROM book_genres bg
                  JOIN genres g ON g.id = bg.genre_id
                  WHERE bg.book_id = b.id ORDER BY g.id)) AS genres
    FROM user_books ub
    JOIN books   b ON b.id = ub.book_id
    JOIN authors a ON a.id = b.author_id
"""


def book_to_json(row):
    """Строка из базы -> книга в том виде, в котором её ждёт сайт."""
    return {"id": row["id"], "title": row["title"], "author": row["author"],
            "status": STATUS_CODES[row["status_id"]],
            "rating": row["rating"], "note": row["note"],
            "genres": row["genres"].split("|") if row["genres"] else []}


def find_genre_ids(conn, names):
    """Названия жанров -> их номера в таблице genres. Неизвестный жанр — None."""
    ids = []
    for name in names:
        row = conn.execute("SELECT id FROM genres WHERE name = ?", (name,)).fetchone()
        if row is None:
            return None
        ids.append(row["id"])
    return ids


def set_genres(conn, book_id, genre_ids):
    """Записывает жанры книги в таблицу-связку book_genres (старые жанры заменяются)."""
    conn.execute("DELETE FROM book_genres WHERE book_id = ?", (book_id,))
    for genre_id in genre_ids:
        conn.execute("INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?)",
                     (book_id, genre_id))


def get_book_id(conn, title, author):
    """Находит книгу в каталоге по названию и автору. Если такой нет — создаёт.
    Автор тоже ищется по имени и создаётся, если его ещё нет."""
    conn.execute("INSERT OR IGNORE INTO authors (name) VALUES (?)", (author,))
    author_id = conn.execute("SELECT id FROM authors WHERE name = ?", (author,)).fetchone()["id"]
    conn.execute("INSERT OR IGNORE INTO books (author_id, title) VALUES (?, ?)",
                 (author_id, title))
    return conn.execute("SELECT id FROM books WHERE author_id = ? AND title = ?",
                        (author_id, title)).fetchone()["id"]


def clean_catalog(conn):
    """Убирает из каталога книги, которых нет ни на чьей полке, и авторов без книг."""
    conn.execute("DELETE FROM books WHERE id NOT IN (SELECT book_id FROM user_books)")
    conn.execute("DELETE FROM authors WHERE id NOT IN (SELECT author_id FROM books)")


# ---------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------
def error(message, code):
    """Ответ с ошибкой в формате JSON, например {"error": "..."} и кодом 400."""
    return jsonify({"error": message}), code


def login_required(view):
    """Пускает дальше, только если пришёл верный токен. Иначе отвечает 401.
    Страница присылает токен в заголовке:  Authorization: Bearer <токен>"""
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        try:
            g.user_id = tokens.loads(token, max_age=TOKEN_LIFETIME)["user_id"]
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            return error("Нужно войти в аккаунт", 401)
        return view(*args, **kwargs)
    return wrapper


def get_json():
    """Достаёт данные, которые прислал браузер (JSON). Если их нет — пустой словарь."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {}
    return data


def check_book(data):
    """Проверяет данные книги. Возвращает (книга, текст_ошибки)."""
    title = " ".join(str(data.get("title", "")).split())      # без лишних пробелов
    author = " ".join(str(data.get("author", "")).split())
    status = data.get("status", "want")
    rating = data.get("rating")
    note = str(data.get("note", "")).strip()
    genres = data.get("genres", [])

    if not title or not author:
        return None, "Укажите название и автора"
    if len(title) > 200 or len(author) > 200 or len(note) > 2000:
        return None, "Слишком длинный текст"
    if status not in STATUS_IDS:
        return None, "Выберите статус из списка"
    if rating is not None:
        if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
            return None, "Оценка должна быть от 1 до 5"

    if not isinstance(genres, list) or len(genres) > 10 or \
            not all(isinstance(name, str) for name in genres):
        return None, "Жанры должны быть списком названий"

    return {"title": title, "author": author, "status": status,
            "rating": rating, "note": note,
            "genres": list(dict.fromkeys(genres))}, None     # без повторов


# ---------------------------------------------------------------
# API: регистрация, вход, выход
# ---------------------------------------------------------------
@bp.route("/register", methods=["POST"])
def api_register():
    data = get_json()
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not name or "@" not in email:
        return error("Введите имя и корректный email", 400)
    if len(password) < 6:
        return error("Пароль должен быть не короче 6 символов", 400)

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),   # сам пароль не храним
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # сработало правило UNIQUE: такая почта уже есть
        return error("Пользователь с такой почтой уже есть", 409)
    finally:
        conn.close()

    return jsonify({"ok": True}), 201


@bp.route("/login", methods=["POST"])
def api_login():
    data = get_json()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return error("Неверная почта или пароль", 401)

    # Выдаём пользователю «пропуск»: страница будет присылать его с каждым запросом
    token = tokens.dumps({"user_id": user["id"]})
    return jsonify({"name": user["name"], "token": token})


@bp.route("/logout", methods=["POST"])
def api_logout():
    # Токен хранится в браузере, поэтому страница сама его удаляет при выходе
    return jsonify({"ok": True})


@bp.route("/me")
@login_required
def api_me():
    """Кто сейчас вошёл. Сайт использует это, чтобы показать имя и проверить вход."""
    conn = get_db()
    user = conn.execute("SELECT name, email FROM users WHERE id = ?",
                        (g.user_id,)).fetchone()
    conn.close()
    if user is None:           # пользователя удалили из базы — считаем, что не вошёл
        return error("Нужно войти в аккаунт", 401)
    return jsonify({"name": user["name"], "email": user["email"]})


# ---------------------------------------------------------------
# API: жанры
# ---------------------------------------------------------------
@bp.route("/genres", methods=["GET"])
@login_required
def api_genres():
    """Список всех жанров (для выбора на странице книги)."""
    conn = get_db()
    rows = conn.execute("SELECT id, name FROM genres ORDER BY id").fetchall()
    conn.close()
    return jsonify([{"id": row["id"], "name": row["name"]} for row in rows])


# ---------------------------------------------------------------
# API: книги
# ---------------------------------------------------------------
@bp.route("/books", methods=["GET"])
@login_required
def api_books():
    """Список всех книг пользователя (новые сверху)."""
    conn = get_db()
    rows = conn.execute(BOOK_SELECT + " WHERE ub.user_id = ? ORDER BY ub.id DESC",
                        (g.user_id,)).fetchall()
    conn.close()
    return jsonify([book_to_json(row) for row in rows])


@bp.route("/books", methods=["POST"])
@login_required
def api_book_add():
    """Добавить книгу на полку."""
    book, problem = check_book(get_json())
    if problem:
        return error(problem, 400)

    conn = get_db()
    try:
        genre_ids = find_genre_ids(conn, book["genres"])
        if genre_ids is None:
            return error("Такого жанра нет", 400)

        book_id = get_book_id(conn, book["title"], book["author"])
        if genre_ids:       # пустой список не стирает жанры, которые уже есть у книги в каталоге
            set_genres(conn, book_id, genre_ids)
        cursor = conn.execute(
            "INSERT INTO user_books (user_id, book_id, status_id, rating, note) "
            "VALUES (?, ?, ?, ?, ?)",
            (g.user_id, book_id, STATUS_IDS[book["status"]], book["rating"], book["note"]),
        )
        conn.commit()
        row = conn.execute(BOOK_SELECT + " WHERE ub.id = ?", (cursor.lastrowid,)).fetchone()
    except sqlite3.IntegrityError:
        # сработало правило UNIQUE (user_id, book_id): такая книга уже на полке
        conn.rollback()
        return error("Такая книга уже есть на вашей полке", 409)
    finally:
        conn.close()
    return jsonify(book_to_json(row)), 201


@bp.route("/books/<int:book_id>", methods=["GET"])
@login_required
def api_book_get(book_id):
    """Одна книга (для страницы редактирования)."""
    conn = get_db()
    row = conn.execute(BOOK_SELECT + " WHERE ub.id = ? AND ub.user_id = ?",
                       (book_id, g.user_id)).fetchone()
    conn.close()
    if row is None:
        return error("Книга не найдена", 404)
    return jsonify(book_to_json(row))


@bp.route("/books/<int:book_id>", methods=["PUT"])
@login_required
def api_book_update(book_id):
    """Изменить книгу."""
    book, problem = check_book(get_json())

    conn = get_db()
    try:
        mine = conn.execute("SELECT id FROM user_books WHERE id = ? AND user_id = ?",
                            (book_id, g.user_id)).fetchone()
        if mine is None:
            return error("Книга не найдена", 404)
        if problem:
            return error(problem, 400)

        genre_ids = find_genre_ids(conn, book["genres"])
        if genre_ids is None:
            return error("Такого жанра нет", 400)

        catalog_id = get_book_id(conn, book["title"], book["author"])
        set_genres(conn, catalog_id, genre_ids)
        conn.execute(
            "UPDATE user_books SET book_id = ?, status_id = ?, rating = ?, note = ? WHERE id = ?",
            (catalog_id, STATUS_IDS[book["status"]], book["rating"], book["note"], book_id),
        )
        clean_catalog(conn)
        conn.commit()
        row = conn.execute(BOOK_SELECT + " WHERE ub.id = ?", (book_id,)).fetchone()
    except sqlite3.IntegrityError:
        conn.rollback()
        return error("Такая книга уже есть на вашей полке", 409)
    finally:
        conn.close()
    return jsonify(book_to_json(row))


@bp.route("/books/<int:book_id>", methods=["DELETE"])
@login_required
def api_book_delete(book_id):
    """Убрать книгу с полки."""
    conn = get_db()
    cursor = conn.execute("DELETE FROM user_books WHERE id = ? AND user_id = ?",
                          (book_id, g.user_id))
    if cursor.rowcount == 0:
        conn.close()
        return error("Книга не найдена", 404)
    clean_catalog(conn)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})
