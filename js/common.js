// Общий код для страниц «Мои книги» и «Карточка книги».

// Проверяем, что пользователь вошёл, и показываем его имя в шапке.
// Если не вошёл — отправляем на страницу входа.
async function checkLogin() {
    var response = await api("/api/me");

    if (!response.ok) {
        localStorage.removeItem("token");
        window.location.href = "index.html";
        return false;
    }

    var user = await response.json();
    document.getElementById("user-name").textContent = user.name;
    return true;
}

// Кнопка «Выйти»
document.getElementById("logout-button").addEventListener("click", async function () {
    await api("/api/logout", { method: "POST" });
    localStorage.removeItem("token");
    window.location.href = "index.html";
});
