from sqlalchemy.orm import Session

from db import engine
from models import Guild, Player, Item, Inventory


with Session(engine) as session:
    # Не добавляем дубликаты при повторном запуске.
    if session.query(Guild).first():
        print(
            "Тестовые данные уже существуют. "
            "Повторное добавление не требуется."
        )
    else:
        guild1 = Guild(
            name="Воины Севера",
            description="Гильдия исследователей",
            created_at="2026-12-06",
        )

        guild2 = Guild(
            name="Тихие маги",
            description="Гильдия магов",
            created_at="2026-12-06",
        )

        session.add_all([guild1, guild2])
        session.flush()

        players = [
            Player(
                username="Temir",
                level=12,
                coins=250,
                guild=guild1,
            ),
            Player(
                username="Aidar",
                level=8,
                coins=140,
                guild=guild1,
            ),
            Player(
                username="Dana",
                level=15,
                coins=500,
                guild=guild2,
            ),
        ]

        items = [
            Item(
                name="Железный меч",
                type="weapon",
                price=100,
                rarity="обычный",
            ),
            Item(
                name="Зелье здоровья",
                type="potion",
                price=25,
                rarity="обычный",
            ),
            Item(
                name="Посох света",
                type="weapon",
                price=300,
                rarity="редкий",
            ),
        ]

        session.add_all(players + items)
        session.flush()

        inventory_rows = [
            Inventory(
                player=players[0],
                item=items[0],
                quantity=1,
            ),
            Inventory(
                player=players[0],
                item=items[1],
                quantity=3,
            ),
            Inventory(
                player=players[1],
                item=items[1],
                quantity=2,
            ),
            Inventory(
                player=players[2],
                item=items[2],
                quantity=1,
            ),
        ]

        session.add_all(inventory_rows)
        session.commit()

        print("Seed готов: добавлены данные в 4 таблицы.")
