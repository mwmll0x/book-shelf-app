// Находим на странице все абзацы с классом "editable"
var paragraphs = document.querySelectorAll(".editable");

// Для каждого абзаца делаем так, чтобы его можно было редактировать
for (var i = 0; i < paragraphs.length; i++) {
    makeEditable(paragraphs[i]);
}

// Эта функция "включает" редактирование для одного абзаца
function makeEditable(paragraph) {

    // dblclick — это двойной клик мышью по абзацу
    paragraph.addEventListener("dblclick", function () {

        // 1. Создаём текстовое поле и кладём в него текущий текст абзаца
        var field = document.createElement("textarea");
        field.className = "edit-field";
        field.value = paragraph.textContent;

        // 2. Заменяем абзац на текстовое поле и сразу ставим в него курсор
        paragraph.replaceWith(field);
        field.focus();

        // Эта переменная нужна, чтобы не сохранить текст два раза подряд
        var saved = false;

        // 3. Функция сохранения: возвращает абзац с новым текстом
        function save() {
            if (saved) {
                return;
            }
            saved = true;

            var newText = field.value.trim();

            // Если поле оставили пустым, оставляем старый текст
            if (newText !== "") {
                paragraph.textContent = newText;
            }

            field.replaceWith(paragraph);
        }

        // 4. Сохраняем, когда пользователь нажал Enter
        field.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault(); // не переносим строку
                save();
            }
        });

        // 5. Сохраняем, когда пользователь кликнул за пределами поля (событие blur)
        field.addEventListener("blur", save);
    });
}
