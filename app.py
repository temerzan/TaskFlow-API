
import sqlite3
import bcrypt
import secrets
import time

from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

app = FastAPI(title="AuthAPI")

DB_NAME = "users.db"

security = HTTPBearer()

# Временное хранилище токенов
tokens = {}

# ---------- ПОДКЛЮЧЕНИЕ К БАЗЕ ----------

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- СОЗДАНИЕ ТАБЛИЦЫ ----------

def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------- МОДЕЛИ ----------

class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=72)

class UserLogin(BaseModel):
    username: str
    password: str = Field(min_length=1, max_length=72)

# ---------- РЕГИСТРАЦИЯ ----------

@app.post("/register", status_code=201)
def register(user: UserRegister):

    password_bytes = user.password.encode("utf-8")

    password_hash = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    ).decode("utf-8")

    conn = get_db()

    try:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (user.username, password_hash)
        )

        conn.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Такой пользователь уже существует"
        )

    finally:
        conn.close()

    return {"message": "Регистрация успешна"}

# ---------- ВХОД ----------

@app.post("/login")
def login(user: UserLogin):

    conn = get_db()

    result = conn.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (user.username,)
    ).fetchone()

    conn.close()

    if result is None:
        raise HTTPException(
            status_code=401,
            detail="Неверный логин или пароль"
        )

    password_bytes = user.password.encode("utf-8")
    saved_hash = result["password_hash"].encode("utf-8")

    if not bcrypt.checkpw(password_bytes, saved_hash):
        raise HTTPException(
            status_code=401,
            detail="Неверный логин или пароль"
        )

    token = secrets.token_urlsafe(32)

    # Токен действует 1 час
    tokens[token] = {
        "username": result["username"],
        "expires": time.time() + 3600
    }

    return {
        "message": "Успешный вход",
        "token": token,
        "token_type": "bearer"
    }

# ---------- ПРОВЕРКА АВТОРИЗАЦИИ ----------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    user = tokens.get(token)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Неверный токен"
        )

    if user["expires"] < time.time():
        tokens.pop(token, None)

        raise HTTPException(
            status_code=401,
            detail="Срок действия токена истёк"
        )

    return user["username"]

# ---------- ЗАЩИЩЁННЫЙ ЭНДПОИНТ ----------

@app.get("/protected")
def protected(username: str = Depends(get_current_user)):

    return {
        "message": "Доступ разрешён",
        "user": username
    }

# ---------- ГЛАВНАЯ ----------

@app.get("/")
def home():
    return {"message": "AuthAPI работает"}