// Этот файл отвечает за регистрацию и вход.
// Он отправляет данные на сервер (в app.py) с помощью fetch и показывает ответ.

// Показываем сообщение под формой: type — "error" или "success"
function showMessage(text, type) {
    var message = document.getElementById("message");
    message.textContent = text;
    message.className = "message " + type;
}

// Отправляет данные на сервер. address — адрес на сервере, data — что отправляем.
// Возвращает ответ сервера и его данные.
async function sendToServer(address, data) {
    var response = await api(address, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });
    var result = await response.json();
    return { ok: response.ok, result: result };
}

// ---------- Регистрация ----------
var registerForm = document.getElementById("register-form");

if (registerForm !== null) {
    registerForm.addEventListener("submit", async function (event) {
        // Не даём браузеру отправить форму самому — отправим через fetch
        event.preventDefault();

        var answer = await sendToServer("/api/register", {
            name: document.getElementById("name").value,
            email: document.getElementById("email").value,
            password: document.getElementById("password").value
        });

        if (answer.ok) {
            showMessage("Аккаунт создан! Переходим ко входу...", "success");
            // Через 1,5 секунды открываем страницу входа
            setTimeout(function () {
                window.location.href = "index.html";
            }, 1500);
        } else {
            showMessage(answer.result.error, "error");
        }
    });
}

// ---------- Вход ----------
var loginForm = document.getElementById("login-form");

if (loginForm !== null) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        var answer = await sendToServer("/api/login", {
            email: document.getElementById("email").value,
            password: document.getElementById("password").value
        });

        if (answer.ok) {
            // Запоминаем пропуск и открываем список книг
            localStorage.setItem("token", answer.result.token);
            window.location.href = "books.html";
        } else {
            showMessage(answer.result.error, "error");
        }
    });
}
