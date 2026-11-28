
import sqlite3
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_NAME = "tasks.db"

# ---------- ПОДКЛЮЧЕНИЕ К БАЗЕ ----------


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- СОЗДАНИЕ ТАБЛИЦЫ ----------


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


init_db()

# ---------- ГЛАВНАЯ СТРАНИЦА ----------


@app.route("/")
def home():
    return render_template("index.html")

# ---------- GET: ПОЛУЧИТЬ ВСЕ ЗАДАЧИ ----------


@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title FROM tasks ORDER BY id"
    ).fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])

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
    cursor = conn.execute(
        "INSERT INTO tasks (title) VALUES (?)",
        (title,)
    )
    conn.commit()

    new_id = cursor.lastrowid
    conn.close()

    return jsonify({"id": new_id, "title": title}), 201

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

    existing = conn.execute(
        "SELECT id FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if existing is None:
        conn.close()
        return jsonify({"error": "Задача не найдена"}), 404

    conn.execute(
        "UPDATE tasks SET title = ? WHERE id = ?",
        (title, task_id)
    )

    conn.commit()
    conn.close()

    return jsonify({"id": task_id, "title": title}), 200

# ---------- DELETE: УДАЛИТЬ ЗАДАЧУ ----------


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    conn = get_db()

    existing = conn.execute(
        "SELECT id FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if existing is None:
        conn.close()
        return jsonify({"error": "Задача не найдена"}), 404

    conn.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Задача удалена"}), 200

# ---------- ЗАПУСК СЕРВЕРА ----------


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
