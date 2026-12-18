// Общие настройки сайта. Подключается на каждой странице первым.

// Адрес сервера (python py/app.py). Страницы можно открывать прямо из папки —
// они сами обращаются к серверу по этому адресу.
var SERVER = "http://127.0.0.1:5000";

// «Пропуск» вошедшего пользователя хранится в браузере
function getToken() {
    return localStorage.getItem("token");
}

// Отправляет запрос на сервер. Работает как обычный fetch, но сама:
//  - подставляет адрес сервера,
//  - прикладывает пропуск (токен), чтобы сервер знал, кто мы.
async function api(path, options) {
    options = options || {};
    options.headers = options.headers || {};
    var token = getToken();
    if (token) {
        options.headers["Authorization"] = "Bearer " + token;
    }
    try {
        return await fetch(SERVER + path, options);
    } catch (e) {
        alert("Не удаётся связаться с сервером.\nЗапустите py/app.py и обновите страницу.");
        throw e;
    }
}
