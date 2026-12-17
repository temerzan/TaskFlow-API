
import logging

from fastapi import FastAPI, Depends, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict, Field

from database import get_session
from db import create_db
from services import (
    get_player,
    create_player,
    update_player,
    delete_player,
    get_statistics,
)
from auth import router as auth_router, get_current_user
from models import User, Player

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="TaskManagerAPI",
    description="API для управления игроками и гильдиями с JWT-авторизацией",
    version="4.0",
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

create_db()

# Подключение авторизации
app.include_router(auth_router)

# Глобальная обработка ошибок


@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.error(
        "Ошибка на %s %s: %s",
        request.method,
        request.url,
        exc,
        exc_info=(type(exc), exc, exc.__traceback__),
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )

# Схема создания игрока


class PlayerCreate(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    level: int = Field(default=1, ge=1)
    coins: int = Field(default=0, ge=0)
    guild_id: int | None = None

# Схема ответа


class PlayerRead(BaseModel):
    id: int
    username: str
    level: int
    coins: int
    guild_id: int | None

    model_config = ConfigDict(from_attributes=True)


# Разрешённые поля сортировки
SORT_FIELDS = {
    "id": Player.id,
    "username": Player.username,
    "level": Player.level,
    "coins": Player.coins,
}

# Получение игроков с пагинацией и фильтрацией


@app.get("/players", response_model=list[PlayerRead])
def players_endpoint(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    min_level: int | None = Query(default=None, ge=1),
    q: str | None = Query(default=None, min_length=1),
    sort: str = Query(default="id"),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    query = session.query(Player)

    # Фильтрация по минимальному уровню
    if min_level is not None:
        query = query.filter(Player.level >= min_level)

    # Поиск по имени
    if q is not None:
        query = query.filter(Player.username.ilike(f"%{q}%"))

    # Безопасная сортировка
    sort_field = SORT_FIELDS.get(sort, Player.id)
    query = query.order_by(sort_field)

    # Пагинация
    return query.offset(offset).limit(limit).all()

# Получение игрока по ID


@app.get("/players/{player_id}", response_model=PlayerRead)
def player_endpoint(
    player_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return get_player(session, player_id)

# Создание игрока


@app.post("/players", response_model=PlayerRead, status_code=201)
def create_player_endpoint(
    data: PlayerCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return create_player(
        session,
        data.username,
        data.level,
        data.coins,
        data.guild_id,
    )

# Изменение игрока


@app.put("/players/{player_id}", response_model=PlayerRead)
def update_player_endpoint(
    player_id: int,
    data: PlayerCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return update_player(
        session,
        player_id,
        data.username,
        data.level,
        data.coins,
        data.guild_id,
    )

# Удаление игрока


@app.delete("/players/{player_id}")
def delete_player_endpoint(
    player_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return delete_player(session, player_id)

# Статистика проекта


@app.get("/statistics")
def statistics_endpoint(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return get_statistics(session)
