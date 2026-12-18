// Страница «Мои книги»: загружает книги с сервера и показывает их таблицей.

var allBooks = [];          // все книги пользователя
var currentStatus = "all";  // какой фильтр выбран сейчас

// Как показывать статусы пользователю
var statusNames = {
    want: "Хочу прочитать",
    reading: "Читаю",
    done: "Прочитано"
};

// Добавляет в строку таблицы ячейку с текстом
function addCell(row, text) {
    var cell = document.createElement("td");
    cell.textContent = text;
    row.appendChild(cell);
    return cell;
}

// Рисует таблицу и цифры на кнопках-фильтрах
function showBooks() {
    var body = document.getElementById("books-body");
    body.innerHTML = "";

    var counts = { all: allBooks.length, want: 0, reading: 0, done: 0 };

    for (var i = 0; i < allBooks.length; i++) {
        var book = allBooks[i];
        counts[book.status] = counts[book.status] + 1;

        // Пропускаем книги, которые не подходят под выбранный фильтр
        if (currentStatus !== "all" && book.status !== currentStatus) {
            continue;
        }

        var row = document.createElement("tr");

        var titleCell = addCell(row, book.title);
        titleCell.className = "title-cell";
        addCell(row, book.author).className = "muted";
        addCell(row, book.genres.length > 0 ? book.genres.join(", ") : "—").className = "muted";

        // Цветная метка статуса
        var statusCell = document.createElement("td");
        var pill = document.createElement("span");
        pill.className = "pill pill-" + book.status;
        pill.textContent = statusNames[book.status];
        statusCell.appendChild(pill);
        row.appendChild(statusCell);

        // Оценка звёздочками
        var stars = "—";
        if (book.rating) {
            stars = "★".repeat(book.rating) + "☆".repeat(5 - book.rating);
        }
        addCell(row, stars).className = "stars";

        // Ссылка «Изменить»
        var actionCell = document.createElement("td");
        actionCell.className = "actions";
        var link = document.createElement("a");
        link.href = "book.html?id=" + book.id;
        link.textContent = "Изменить";
        actionCell.appendChild(link);
        row.appendChild(actionCell);

        body.appendChild(row);
    }

    // Цифры на кнопках и подсветка выбранной
    var tabs = document.querySelectorAll(".tab");
    for (var j = 0; j < tabs.length; j++) {
        var status = tabs[j].dataset.status;
        tabs[j].querySelector(".count").textContent = counts[status];
        tabs[j].classList.toggle("active", status === currentStatus);
    }

    // Если книг нет — показываем надпись
    document.getElementById("empty").hidden = body.children.length > 0;
}

// Клик по кнопке-фильтру
var tabButtons = document.querySelectorAll(".tab");
for (var k = 0; k < tabButtons.length; k++) {
    tabButtons[k].addEventListener("click", function () {
        currentStatus = this.dataset.status;
        showBooks();
    });
}

// Запуск страницы: проверяем вход и загружаем книги
async function start() {
    var loggedIn = await checkLogin();
    if (!loggedIn) {
        return;
    }

    var response = await api("/api/books");
    allBooks = await response.json();
    showBooks();
}

start();
