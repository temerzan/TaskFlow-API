
import pytest
import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_tasks.db"

    monkeypatch.setattr(app_module, "DB_NAME", str(db_path))

    app_module.init_db()
    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as test_client:
        yield test_client


def test_get_empty_tasks(client):
    response = client.get("/api/tasks")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_task(client):
    response = client.post(
        "/api/tasks",
        json={"title": "Изучить Python"}
    )
    assert response.status_code == 201
    assert response.get_json()["title"] == "Изучить Python"


@pytest.mark.parametrize("data", [
    {},
    {"title": 123},
    {"title": ""},
    {"title": "   "}
])
def test_create_invalid_task(client, data):
    response = client.post("/api/tasks", json=data)
    assert response.status_code == 400


def test_update_task(client):
    created = client.post(
        "/api/tasks",
        json={"title": "Старая задача"}
    )
    task_id = created.get_json()["id"]

    response = client.put(
        f"/api/tasks/{task_id}",
        json={"title": "Новая задача"}
    )

    assert response.status_code == 200
    assert response.get_json()["title"] == "Новая задача"


def test_update_missing_task(client):
    response = client.put(
        "/api/tasks/999",
        json={"title": "Новая задача"}
    )
    assert response.status_code == 404


def test_delete_task(client):
    created = client.post(
        "/api/tasks",
        json={"title": "Удалить меня"}
    )
    task_id = created.get_json()["id"]

    response = client.delete(f"/api/tasks/{task_id}")

    assert response.status_code == 200
    assert response.get_json()["message"] == "Задача удалена"


def test_delete_missing_task(client):
    response = client.delete("/api/tasks/999")
    assert response.status_code == 404


def test_task_is_saved(client):
    client.post(
        "/api/tasks",
        json={"title": "Проверка сохранения"}
    )

    response = client.get("/api/tasks")
    tasks = response.get_json()

    assert len(tasks) == 1
    assert tasks[0]["title"] == "Проверка сохранения"


@pytest.mark.parametrize("title", [
    "Домашняя работа",
    "Изучить Flask",
    "Создать API",
    "Подготовиться к уроку"
])
def test_create_different_titles(client, title):
    response = client.post(
        "/api/tasks",
        json={"title": title}
    )

    assert response.status_code == 201
    assert response.get_json()["title"] == title
