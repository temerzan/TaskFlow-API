
import sqlite3
import logging

from flask import Flask, jsonify, request, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_NAME = "tasks.db"

# ---------- НАСТРОЙКА ЛОГИРОВАНИЯ ----------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("app.log", encoding="utf-8"),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger("TaskManagerAPI")


# ---------- ПОДКЛЮЧЕНИЕ К БАЗЕ ----------

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# ---------- СОЗДАНИЕ ТАБЛИЦЫ ----------

def init_db():
    conn = get_db()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL
            )
        """)
        conn.commit()
        logger.info("База данных успешно инициализирована")
    finally:
        conn.close()


init_db()


# ---------- ЛОГИРОВАНИЕ ЗАПРОСОВ ----------

@app.before_request
def log_request():
    logger.info(
        "Запрос: %s %s",
        request.method,
        request.path
    )


@app.after_request
def log_response(response):
    logger.info(
        "Ответ сервера: %s",
        response.status_code
    )
    return response


# ---------- HEALTH CHECK ----------

@app.route("/health", methods=["GET"])
def health_check():
    try:
        conn = get_db()
        conn.execute("SELECT 1")
        conn.close()

        return jsonify({
            "status": "ok",
            "message": "Сервер работает нормально"
        }), 200

    except sqlite3.Error:
        logger.error("База данных недоступна")

        return jsonify({
            "status": "error",
            "message": "База данных недоступна"
        }), 503


# ---------- ГЛАВНАЯ СТРАНИЦА ----------

@app.route("/")
def home():
    return render_template("index.html")


# ---------- GET: ПОЛУЧИТЬ ВСЕ ЗАДАЧИ ----------

@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    conn = get_db()

    try:
        rows = conn.execute(
            "SELECT id, title FROM tasks ORDER BY id"
        ).fetchall()

        return jsonify([dict(row) for row in rows])

    except sqlite3.Error:
        logger.exception("Ошибка получения задач")
        return jsonify({"error": "Ошибка базы данных"}), 500

    finally:
        conn.close()


# ---------- POST: СОЗДАТЬ ЗАДАЧУ ----------

@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = request.get_json(silent=True)

    if not data or not isinstance(data.get("title"), str):
        return jsonify({"error": "title обязателен"}), 400

    title = data["title"].strip()

    if not title:
        return jsonify({"error": "Название не может быть пустым"}), 400

    conn = get_db()

    try:
        cursor = conn.execute(
            "INSERT INTO tasks (title) VALUES (?)",
            (title,)
        )
        conn.commit()

        new_id = cursor.lastrowid

        return jsonify({
            "id": new_id,
            "title": title
        }), 201

    except sqlite3.Error:
        logger.exception("Ошибка создания задачи")
        return jsonify({"error": "Ошибка базы данных"}), 500

    finally:
        conn.close()


# ---------- PUT: ИЗМЕНИТЬ ЗАДАЧУ ----------

@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    data = request.get_json(silent=True)

    if not data or not isinstance(data.get("title"), str):
        return jsonify({"error": "title обязателен"}), 400

    title = data["title"].strip()

    if not title:
        return jsonify({"error": "Название не может быть пустым"}), 400

    conn = get_db()

    try:
        existing = conn.execute(
            "SELECT id FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if existing is None:
            return jsonify({"error": "Задача не найдена"}), 404

        conn.execute(
            "UPDATE tasks SET title = ? WHERE id = ?",
            (title, task_id)
        )

        conn.commit()

        return jsonify({
            "id": task_id,
            "title": title
        }), 200

    except sqlite3.Error:
        logger.exception("Ошибка изменения задачи")
        return jsonify({"error": "Ошибка базы данных"}), 500

    finally:
        conn.close()


# ---------- DELETE: УДАЛИТЬ ЗАДАЧУ ----------

@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    conn = get_db()

    try:
        existing = conn.execute(
            "SELECT id FROM tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if existing is None:
            return jsonify({"error": "Задача не найдена"}), 404

        conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        conn.commit()

        return jsonify({
            "message": "Задача удалена"
        }), 200

    except sqlite3.Error:
        logger.exception("Ошибка удаления задачи")
        return jsonify({"error": "Ошибка базы данных"}), 500

    finally:
        conn.close()


# ---------- ОБРАБОТКА ОШИБОК ----------

@app.errorhandler(404)
def not_found(error):
    logger.warning("Запрошен несуществующий адрес")
    return jsonify({"error": "Страница не найдена"}), 404


@app.errorhandler(500)
def server_error(error):
    logger.error("Внутренняя ошибка сервера")
    return jsonify({"error": "Внутренняя ошибка сервера"}), 500


# ---------- ЗАПУСК СЕРВЕРА ----------

if __name__ == "__main__":
    logger.info("TaskManagerAPI запускается")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
