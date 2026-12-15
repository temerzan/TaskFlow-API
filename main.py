
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict, Field

from models import Player
from database import get_session
from db import create_db

from services import (
    get_players,
    get_player,
    create_player,
    update_player,
    delete_player,
    get_statistics
)

from auth import router as auth_router, get_current_user
from models import User


app = FastAPI(
    title="TaskManagerAPI",
    description="API для управления игроками и гильдиями с JWT-авторизацией",
    version="3.0"
)

create_db()

# Подключаем маршруты авторизации
app.include_router(auth_router)


# Схема создания и изменения игрока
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


# Получить всех игроков (только для авторизованных)
@app.get("/players", response_model=list[PlayerRead])
def players_endpoint(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return get_players(session)


# Получить игрока по ID (только для авторизованных)
@app.get("/players/{player_id}", response_model=PlayerRead)
def player_endpoint(
    player_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return get_player(session, player_id)


# Создать игрока (только для авторизованных)
@app.post("/players", response_model=PlayerRead, status_code=201)
def create_player_endpoint(
    data: PlayerCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return create_player(
        session,
        data.username,
        data.level,
        data.coins,
        data.guild_id
    )


# Изменить игрока (только для авторизованных)
@app.put("/players/{player_id}", response_model=PlayerRead)
def update_player_endpoint(
    player_id: int,
    data: PlayerCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return update_player(
        session,
        player_id,
        data.username,
        data.level,
        data.coins,
        data.guild_id
    )


# Удалить игрока (только для авторизованных)
@app.delete("/players/{player_id}")
def delete_player_endpoint(
    player_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return delete_player(session, player_id)


# Статистика проекта (только для авторизованных)
@app.get("/statistics")
def statistics_endpoint(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    return get_statistics(session)
