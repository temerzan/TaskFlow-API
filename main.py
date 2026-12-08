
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

app = FastAPI(
    title="TaskManagerAPI",
    description="API для управления игроками и гильдиями",
    version="2.0"
)

create_db()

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

# Получить всех игроков
@app.get("/players", response_model=list[PlayerRead])
def players_endpoint(session: Session = Depends(get_session)):
    return get_players(session)

# Получить игрока по ID
@app.get("/players/{player_id}", response_model=PlayerRead)
def player_endpoint(
    player_id: int,
    session: Session = Depends(get_session)
):
    return get_player(session, player_id)

# Создать игрока
@app.post("/players", response_model=PlayerRead, status_code=201)
def create_player_endpoint(
    data: PlayerCreate,
    session: Session = Depends(get_session)
):
    return create_player(
        session,
        data.username,
        data.level,
        data.coins,
        data.guild_id
    )

# Изменить игрока
@app.put("/players/{player_id}", response_model=PlayerRead)
def update_player_endpoint(
    player_id: int,
    data: PlayerCreate,
    session: Session = Depends(get_session)
):
    return update_player(
        session,
        player_id,
        data.username,
        data.level,
        data.coins,
        data.guild_id
    )

# Удалить игрока
@app.delete("/players/{player_id}")
def delete_player_endpoint(
    player_id: int,
    session: Session = Depends(get_session)
):
    return delete_player(session, player_id)

# Уникальная функция: статистика проекта
@app.get("/statistics")
def statistics_endpoint(
    session: Session = Depends(get_session)
):
    return get_statistics(session)