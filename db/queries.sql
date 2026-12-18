-- SQL-запросы приложения «Книжная полка».
-- Все они выполняются в py/api.py. Знак ? — место, куда сервер подставляет значение
-- (так данные пользователя не могут испортить запрос).

-- ============================================================
-- Пользователи
-- ============================================================

-- Регистрация (POST /api/register): добавить пользователя.
-- Если email уже занят, сработает UNIQUE и сайт ответит «Пользователь с такой почтой уже есть».
INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?);

-- Вход (POST /api/login): найти пользователя по почте.
SELECT * FROM users WHERE email = ?;

-- Кто вошёл (GET /api/me): имя и почта по номеру пользователя.
SELECT name, email FROM users WHERE id = ?;

-- ============================================================
-- Каталог: авторы и книги
-- ============================================================

-- Добавить автора, если такого ещё нет, и получить его номер.
INSERT OR IGNORE INTO authors (name) VALUES (?);
SELECT id FROM authors WHERE name = ?;

-- Добавить книгу в каталог, если такой ещё нет, и получить её номер.
INSERT OR IGNORE INTO books (author_id, title) VALUES (?, ?);
SELECT id FROM books WHERE author_id = ? AND title = ?;

-- ============================================================
-- Жанры
-- ============================================================

-- Список жанров (GET /api/genres): флажки на странице книги.
SELECT id, name FROM genres ORDER BY id;

-- Номер жанра по названию (проверка, что такой жанр есть).
SELECT id FROM genres WHERE name = ?;

-- Жанры книги (POST и PUT /api/books): старые убираем, выбранные записываем в таблицу-связку.
DELETE FROM book_genres WHERE book_id = ?;
INSERT INTO book_genres (book_id, genre_id) VALUES (?, ?);

-- ============================================================
-- Полка пользователя (таблица user_books)
-- ============================================================

-- Добавление книги на полку (POST /api/books).
-- Если книга уже на полке, сработает UNIQUE (user_id, book_id) и сайт ответит 409.
INSERT INTO user_books (user_id, book_id, status_id, rating, note) VALUES (?, ?, ?, ?, ?);

-- Список книг пользователя (GET /api/books): JOIN трёх таблиц, новые сверху.
-- Жанры книги собирает в одну строку агрегатная функция GROUP_CONCAT (JOIN book_genres и genres).
SELECT ub.id, b.title, a.name AS author, ub.status_id, ub.rating, ub.note,
       (SELECT GROUP_CONCAT(name, '|')
        FROM (SELECT g.name FROM book_genres bg
              JOIN genres g ON g.id = bg.genre_id
              WHERE bg.book_id = b.id ORDER BY g.id)) AS genres
FROM user_books ub
JOIN books   b ON b.id = ub.book_id
JOIN authors a ON a.id = b.author_id
WHERE ub.user_id = ?
ORDER BY ub.id DESC;

-- Одна книга пользователя (GET /api/books/<id>, страница редактирования).
-- Условие по user_id не даёт открыть чужую книгу.
SELECT ub.id, b.title, a.name AS author, ub.status_id, ub.rating, ub.note,
       (SELECT GROUP_CONCAT(name, '|')
        FROM (SELECT g.name FROM book_genres bg
              JOIN genres g ON g.id = bg.genre_id
              WHERE bg.book_id = b.id ORDER BY g.id)) AS genres
FROM user_books ub
JOIN books   b ON b.id = ub.book_id
JOIN authors a ON a.id = b.author_id
WHERE ub.id = ? AND ub.user_id = ?;

-- Та же книга по номеру записи (ответ сервера после добавления и изменения).
SELECT ub.id, b.title, a.name AS author, ub.status_id, ub.rating, ub.note,
       (SELECT GROUP_CONCAT(name, '|')
        FROM (SELECT g.name FROM book_genres bg
              JOIN genres g ON g.id = bg.genre_id
              WHERE bg.book_id = b.id ORDER BY g.id)) AS genres
FROM user_books ub
JOIN books   b ON b.id = ub.book_id
JOIN authors a ON a.id = b.author_id
WHERE ub.id = ?;

-- Проверка, что книга принадлежит пользователю (перед изменением, PUT /api/books/<id>).
SELECT id FROM user_books WHERE id = ? AND user_id = ?;

-- Изменение книги (PUT /api/books/<id>): новая книга из каталога, статус, оценка, заметка.
UPDATE user_books
SET book_id = ?, status_id = ?, rating = ?, note = ?
WHERE id = ?;

-- Удаление книги с полки (DELETE /api/books/<id>).
DELETE FROM user_books WHERE id = ? AND user_id = ?;

-- ============================================================
-- Уборка каталога (после изменения и удаления книги)
-- ============================================================

-- Убрать книги, которых нет ни на одной полке.
DELETE FROM books WHERE id NOT IN (SELECT book_id FROM user_books);

-- Убрать авторов, у которых не осталось книг.
DELETE FROM authors WHERE id NOT IN (SELECT author_id FROM books);
