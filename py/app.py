# Запуск сервера. Сам API (эндпоинты /api/...) находится в файле api.py.
import os

from flask import Flask, send_from_directory, redirect, abort

from api import bp, init_db, ROOT_DIR

# Папки сайта, которые сервер отдаёт браузеру (папки db и py остаются закрытыми)
SITE_FOLDERS = ["html", "css", "js"]

app = Flask(__name__)
app.register_blueprint(bp)          # подключаем эндпоинты из api.py


# ---------------------------------------------------------------
# Разрешаем страницам, открытым из файла (file://), обращаться к серверу
# ---------------------------------------------------------------
@app.after_request
def allow_other_origins(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


# ---------------------------------------------------------------
# Страницы сайта (папки html, css, js)
# ---------------------------------------------------------------
@app.route("/")
def home():
    return redirect("/html/index.html")


@app.route("/<folder>/<path:filename>")
def site_file(folder, filename):
    """Отдаёт файл сайта, например /html/index.html или /css/style.css."""
    if folder not in SITE_FOLDERS:
        abort(404)
    # send_from_directory не даёт выйти за пределы папки (защита от ../)
    return send_from_directory(os.path.join(ROOT_DIR, folder), filename)


# ---------------------------------------------------------------
# Запуск
# ---------------------------------------------------------------
init_db()

if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        print("Сервер запущен: http://127.0.0.1:5000")
        print("Теперь откройте html/index.html (можно перетащить файл в браузер).")
    app.run(debug=True)
