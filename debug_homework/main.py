
import sqlite3
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Debug Homework API")

DB = "debug_tasks.db"


# Подключение к базе данных
def get_connection():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection


# Создание таблицы и тестовых задач
def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                done INTEGER DEFAULT 0,
                priority INTEGER DEFAULT 0
            )
        """)

        count = conn.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]

        if count == 0:
            conn.executemany(
                """
                INSERT INTO tasks (title, done, priority)
                VALUES (?, ?, ?)
                """,
                [
                    ("Изучить Python", 0, 10),
                    ("Создать API", 0, 8),
                    ("Изучить SQL", 1, 5),
                    ("Сделать проект", 0, 9),
                    ("Прочитать документацию", 0, 6),
                    ("Изучить Debugger", 1, 7)
                ]
            )


init_db()


# Главная страница
@app.get("/")
def home():
    return {"message": "Debug Homework работает!"}


# 1. GET /tasks/top
# Исправлено: забытый return
@app.get("/tasks/top")
def get_top_tasks():
    with get_connection() as conn:
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE done = 0"
        ).fetchall()

    tasks = sorted(
        [dict(task) for task in tasks],
        key=lambda task: task["priority"],
        reverse=True
    )

    top = tasks[:5]

    return top


# 2. GET /tasks/page
# Исправлено: ошибка на единицу
@app.get("/tasks/page")
def get_tasks_page(page: int = 1, page_size: int = 3):

    if page < 1 or page_size < 1:
        raise HTTPException(
            status_code=400,
            detail="Номер страницы и размер должны быть больше нуля"
        )

    offset = (page - 1) * page_size

    with get_connection() as conn:
        tasks = conn.execute(
            "SELECT * FROM tasks LIMIT ? OFFSET ?",
            (page_size, offset)
        ).fetchall()

    return [dict(task) for task in tasks]


# 3. PUT /tasks/done
# Исправлено: неправильный SQL
@app.put("/tasks/done")
def mark_tasks_done(task_id: int):

    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE tasks SET done = 1 WHERE id = ?",
            (task_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Задача не найдена"
            )

    return {
        "message": "Задача отмечена выполненной"
    }


# 4. POST /tasks
# Исправлено: логическая ошибка
@app.post("/tasks")
def create_task(title: str, priority: int = 0):

    if not title.strip():
        raise HTTPException(
            status_code=400,
            detail="Название задачи не может быть пустым"
        )

    with get_connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE done = 0"
        ).fetchone()[0]

        if count >= 50:
            raise HTTPException(
                status_code=400,
                detail="Слишком много активных задач"
            )

        cursor = conn.execute(
            """
            INSERT INTO tasks (title, priority)
            VALUES (?, ?)
            """,
            (title, priority)
        )

        return {
            "id": cursor.lastrowid,
            "title": title,
            "priority": priority
        }


# 5. DELETE /tasks/{task_id}
# Исправлено: race condition
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):

    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM tasks WHERE id = ?",
            (task_id,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Задача не найдена"
            )

    return {
        "message": "Задача удалена"
    }
