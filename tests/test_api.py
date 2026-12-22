import pytest
import database

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from auth import hash_password
from database import get_session
from main import app
from models import Base, Guild, Player, User
from services import get_players


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client, db_session):
    user = User(
        username="testuser",
        hashed_password=hash_password("testpassword123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    response = client.post(
        "/auth/login",
        data={
            "username": "testuser",
            "password": "testpassword123",
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


def test_register_success(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "newuser",
            "password": "password123",
        },
    )

    assert response.status_code == 201
    assert response.json()["username"] == "newuser"


def test_register_duplicate(client):
    data = {
        "username": "newuser",
        "password": "password123",
    }

    client.post("/auth/register", json=data)
    response = client.post("/auth/register", json=data)

    assert response.status_code == 400


def test_register_invalid_data(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "ab",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_login_invalid_password(client):
    client.post(
        "/auth/register",
        json={
            "username": "newuser",
            "password": "password123",
        },
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "newuser",
            "password": "wrongpassword",
        },
    )

    assert response.status_code == 401


def test_current_user(client, auth_headers):
    response = client.get("/auth/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["username"] == "testuser"


def test_protected_route_without_token(client):
    response = client.get("/players")

    assert response.status_code == 401


def test_create_and_get_player(client, auth_headers):
    response = client.post(
        "/players",
        headers=auth_headers,
        json={
            "username": "PlayerOne",
            "level": 5,
            "coins": 100,
        },
    )

    assert response.status_code == 201
    player_id = response.json()["id"]

    response = client.get(
        f"/players/{player_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["username"] == "PlayerOne"


def test_get_missing_player(client, auth_headers):
    response = client.get(
        "/players/9999",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_update_player(client, auth_headers):
    created = client.post(
        "/players",
        headers=auth_headers,
        json={"username": "OldName", "level": 1, "coins": 10},
    )

    player_id = created.json()["id"]

    response = client.put(
        f"/players/{player_id}",
        headers=auth_headers,
        json={"username": "NewName", "level": 10, "coins": 500},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "NewName"
    assert response.json()["level"] == 10


def test_delete_player(client, auth_headers):
    created = client.post(
        "/players",
        headers=auth_headers,
        json={"username": "DeleteMe", "level": 1, "coins": 0},
    )

    player_id = created.json()["id"]

    response = client.delete(
        f"/players/{player_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200

    response = client.get(
        f"/players/{player_id}",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_delete_missing_player(client, auth_headers):
    response = client.delete(
        "/players/9999",
        headers=auth_headers,
    )

    assert response.status_code == 404


def test_create_player_with_missing_guild(client, auth_headers):
    response = client.post(
        "/players",
        headers=auth_headers,
        json={
            "username": "PlayerOne",
            "level": 1,
            "coins": 0,
            "guild_id": 9999,
        },
    )

    assert response.status_code == 404


def test_update_player_with_missing_guild(client, auth_headers):
    created = client.post(
        "/players",
        headers=auth_headers,
        json={"username": "PlayerOne", "level": 1, "coins": 0},
    )

    player_id = created.json()["id"]

    response = client.put(
        f"/players/{player_id}",
        headers=auth_headers,
        json={
            "username": "PlayerOne",
            "level": 2,
            "coins": 10,
            "guild_id": 9999,
        },
    )

    assert response.status_code == 404


def test_players_filter_search_sort_and_pagination(
    client,
    auth_headers,
):
    for name, level in [
        ("Charlie", 5),
        ("Mark", 3),
        ("Tom", 1),
    ]:
        client.post(
            "/players",
            headers=auth_headers,
            json={"username": name, "level": level, "coins": 10},
        )

    response = client.get(
        "/players?min_level=3&q=a&sort=username&limit=1&offset=0",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["username"] == "Charlie"

    response = client.get(
        "/players?sort=unknown",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_players_invalid_pagination(client, auth_headers):
    response = client.get(
        "/players?limit=0",
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_statistics_empty(client, auth_headers):
    response = client.get(
        "/statistics",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_players"] == 0
    assert response.json()["total_guilds"] == 0
    assert response.json()["average_level"] == 0
    assert response.json()["strongest_player"] is None


def test_statistics_with_players(client, auth_headers):
    client.post(
        "/players",
        headers=auth_headers,
        json={"username": "First", "level": 2, "coins": 10},
    )

    client.post(
        "/players",
        headers=auth_headers,
        json={"username": "Second", "level": 6, "coins": 20},
    )

    response = client.get(
        "/statistics",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_players"] == 2
    assert response.json()["players_without_guild"] == 2
    assert response.json()["average_level"] == 4
    assert response.json()["strongest_player"] == "Second"


def test_create_player_when_guild_is_full(
    client,
    auth_headers,
    db_session,
):
    guild = Guild(name="Full Guild", description="Test guild")
    db_session.add(guild)
    db_session.commit()
    db_session.refresh(guild)

    players = [
        Player(
            username=f"Member{i}",
            level=1,
            coins=0,
            guild_id=guild.id,
        )
        for i in range(50)
    ]

    db_session.add_all(players)
    db_session.commit()

    response = client.post(
        "/players",
        headers=auth_headers,
        json={
            "username": "ExtraMember",
            "level": 1,
            "coins": 0,
            "guild_id": guild.id,
        },
    )

    assert response.status_code == 400


def test_update_player_when_guild_is_full(
    client,
    auth_headers,
    db_session,
):
    guild = Guild(name="Full Guild", description="Test guild")
    db_session.add(guild)
    db_session.commit()
    db_session.refresh(guild)

    players = [
        Player(
            username=f"Member{i}",
            level=1,
            coins=0,
            guild_id=guild.id,
        )
        for i in range(50)
    ]

    target = Player(
        username="Target",
        level=1,
        coins=0,
    )

    db_session.add_all(players + [target])
    db_session.commit()
    db_session.refresh(target)

    response = client.put(
        f"/players/{target.id}",
        headers=auth_headers,
        json={
            "username": "Target",
            "level": 2,
            "coins": 10,
            "guild_id": guild.id,
        },
    )

    assert response.status_code == 400


def test_get_players_service(db_session):
    result = get_players(db_session)

    assert result == []


def test_database_session_closes(monkeypatch):
    class FakeSession:
        closed = False

        def close(self):
            self.closed = True

    fake_session = FakeSession()

    monkeypatch.setattr(
        database,
        "SessionLocal",
        lambda: fake_session,
    )

    generator = database.get_session()

    assert next(generator) is fake_session

    with pytest.raises(StopIteration):
        next(generator)

    assert fake_session.closed is True
