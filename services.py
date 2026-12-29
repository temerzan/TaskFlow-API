
from sqlalchemy.orm import Session
from fastapi import HTTPException

from models import Player, Guild

# Получить всех игроков


def get_players(session: Session):
    return session.query(Player).all()

# Получить игрока по ID


def get_player(session: Session, player_id: int):
    player = session.get(Player, player_id)

    if player is None:
        raise HTTPException(
            status_code=404,
            detail="Игрок не найден"
        )

    return player

# Создать игрока


def create_player(
    session: Session,
    username: str,
    level: int,
    coins: int,
    guild_id: int | None
):
    if guild_id is not None:
        guild = session.get(Guild, guild_id)

        if guild is None:
            raise HTTPException(
                status_code=404,
                detail="Гильдия не найдена"
            )

        count = session.query(Player).filter_by(
            guild_id=guild_id
        ).count()

        if count >= 50:
            raise HTTPException(
                status_code=400,
                detail="В гильдии не может быть больше 50 игроков"
            )

    player = Player(
        username=username,
        level=level,
        coins=coins,
        guild_id=guild_id
    )

    session.add(player)
    session.commit()
    session.refresh(player)

    return player

# Изменить игрока


def update_player(
    session: Session,
    player_id: int,
    username: str,
    level: int,
    coins: int,
    guild_id: int | None
):
    player = get_player(session, player_id)

    if guild_id is not None:
        guild = session.get(Guild, guild_id)

        if guild is None:
            raise HTTPException(
                status_code=404,
                detail="Гильдия не найдена"
            )

        count = session.query(Player).filter_by(
            guild_id=guild_id
        ).filter(Player.id != player_id).count()

        if count >= 50:
            raise HTTPException(
                status_code=400,
                detail="В гильдии не может быть больше 50 игроков"
            )

    player.username = username
    player.level = level
    player.coins = coins
    player.guild_id = guild_id

    session.commit()
    session.refresh(player)

    return player

# Удалить игрока


def delete_player(session: Session, player_id: int):
    player = get_player(session, player_id)

    session.delete(player)
    session.commit()

    return {"detail": "Игрок удалён"}

# Уникальная функция: статистика проекта


def get_statistics(session: Session):
    total_players = session.query(Player).count()
    total_guilds = session.query(Guild).count()

    players_without_guild = session.query(Player).filter_by(
        guild_id=None
    ).count()

    average_level = session.query(
        Player.level
    ).all()

    average = (
        round(sum(player.level for player in average_level) / total_players, 2)
        if total_players > 0
        else 0
    )

    strongest_player = session.query(Player).order_by(
        Player.level.desc()
    ).first()

    return {
        "total_players": total_players,
        "total_guilds": total_guilds,
        "players_without_guild": players_without_guild,
        "average_level": average,
        "strongest_player": (
            strongest_player.username if strongest_player else None
        )
    }
