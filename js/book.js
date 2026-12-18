// Страница «Карточка книги»: добавление новой книги или изменение существующей.

// Если в адресе есть ?id=5 — редактируем книгу №5, если нет — добавляем новую
var params = new URLSearchParams(window.location.search);
var bookId = params.get("id");

var form = document.getElementById("book-form");
var deleteButton = document.getElementById("delete-button");

// Загружаем жанры с сервера и рисуем под них флажки
async function loadGenres() {
    var response = await api("/api/genres");
    var genres = await response.json();
    var list = document.getElementById("genre-list");

    for (var i = 0; i < genres.length; i++) {
        var label = document.createElement("label");
        label.className = "genre-option";

        var box = document.createElement("input");
        box.type = "checkbox";
        box.value = genres[i].name;

        label.appendChild(box);
        label.appendChild(document.createTextNode(" " + genres[i].name));
        list.appendChild(label);
    }
}

// Названия отмеченных жанров
function checkedGenres() {
    var boxes = document.querySelectorAll("#genre-list input:checked");
    var names = [];
    for (var i = 0; i < boxes.length; i++) {
        names.push(boxes[i].value);
    }
    return names;
}

// Показываем сообщение об ошибке под формой
function showError(text) {
    var message = document.getElementById("message");
    message.textContent = text;
    message.className = "message error";
}

// Запуск страницы
async function start() {
    var loggedIn = await checkLogin();
    if (!loggedIn) {
        return;
    }

    await loadGenres();

    // Режим «новая книга» — ничего больше делать не нужно
    if (bookId === null) {
        return;
    }

    // Режим «редактирование»: меняем заголовок и загружаем книгу с сервера
    document.getElementById("page-title").textContent = "Редактирование книги";
    document.title = "Редактирование книги — Книжная полка";
    deleteButton.hidden = false;

    var response = await api("/api/books/" + encodeURIComponent(bookId));
    if (!response.ok) {
        window.location.href = "books.html";
        return;
    }

    // Кладём данные книги в поля формы
    var book = await response.json();
    document.getElementById("title").value = book.title;
    document.getElementById("author").value = book.author;
    document.getElementById("status").value = book.status;
    document.getElementById("rating").value = book.rating === null ? "" : book.rating;
    document.getElementById("note").value = book.note;

    // Отмечаем жанры книги
    var boxes = document.querySelectorAll("#genre-list input");
    for (var i = 0; i < boxes.length; i++) {
        boxes[i].checked = book.genres.indexOf(boxes[i].value) !== -1;
    }
}

// Нажатие «Сохранить»
form.addEventListener("submit", async function (event) {
    event.preventDefault();

    var ratingValue = document.getElementById("rating").value;

    var data = {
        title: document.getElementById("title").value,
        author: document.getElementById("author").value,
        status: document.getElementById("status").value,
        rating: ratingValue === "" ? null : Number(ratingValue),
        note: document.getElementById("note").value,
        genres: checkedGenres()
    };

    // Новая книга — запрос POST, существующая — PUT
    var address = "/api/books";
    var method = "POST";
    if (bookId !== null) {
        address = "/api/books/" + encodeURIComponent(bookId);
        method = "PUT";
    }

    var response = await api(address, {
        method: method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });

    if (response.ok) {
        window.location.href = "books.html";
    } else {
        var result = await response.json();
        showError(result.error);
    }
});

// Нажатие «Удалить книгу»
deleteButton.addEventListener("click", async function () {
    if (!confirm("Удалить эту книгу?")) {
        return;
    }

    await api("/api/books/" + encodeURIComponent(bookId), { method: "DELETE" });
    window.location.href = "books.html";
});

start();
