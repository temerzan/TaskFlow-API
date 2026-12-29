from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Guild(Base):
    __tablename__ = "guilds"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String)
    created_at = Column(String)

    players = relationship("Player", back_populates="guild")


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False)
    level = Column(Integer, default=1)
    coins = Column(Integer, default=0)
    guild_id = Column(Integer, ForeignKey("guilds.id"))

    guild = relationship("Guild", back_populates="players")
    inventory = relationship("Inventory", back_populates="player")


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    type = Column(String)
    price = Column(Integer, default=0)
    rarity = Column(String)

    inventory = relationship("Inventory", back_populates="item")


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    quantity = Column(Integer, default=1)

    player = relationship("Player", back_populates="inventory")
    item = relationship("Item", back_populates="inventory")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
