import pytest

from fastapi.testclient import TestClient
from sqlmodel import create_engine

from models import MemoryCreate

from main import app



client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_database(tmp_path, monkeypatch):
    import database

    test_database_file = tmp_path / "test_memories.db"

    test_engine = create_engine(
        f"sqlite:///{test_database_file}",
        connect_args={"check_same_thread": False},
    )

    monkeypatch.setattr(database, "engine", test_engine)

    database.create_db_and_tables()

def test_read_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Agent Memory API"}

def test_memory_create_model():
    memory = MemoryCreate(
        user_id="frank",
        content="正在学习 SQLModel",
        category="learning",
    )

    assert memory.user_id == "frank"
    assert memory.category == "learning"

def test_memory_table_model():
    from models import Memory

    memory = Memory(
        user_id="frank",
        content="正在学习数据库模型",
        category="learning",
    )

    assert memory.id is None
    assert memory.created_at is not None

def test_create_database_tables(tmp_path):
    from sqlalchemy import inspect
    from sqlmodel import create_engine

    import database

    test_database_file = tmp_path / "test_memories.db"

    test_engine = create_engine(
        f"sqlite:///{test_database_file}",
        connect_args={"check_same_thread": False},
    )

    database.create_db_and_tables(test_engine)

    table_names = inspect(test_engine).get_table_names()

    assert "memory" in table_names

def test_app_startup_creates_database_table(tmp_path, monkeypatch):
    from sqlalchemy import inspect
    from sqlmodel import create_engine

    import database
    import main

    test_database_file = tmp_path / "startup_memories.db"

    test_engine = create_engine(
        f"sqlite:///{test_database_file}",
        connect_args={"check_same_thread": False},
    )

    monkeypatch.setattr(database, "engine", test_engine)

    with TestClient(main.app):
        pass

    table_names = inspect(test_engine).get_table_names()

    assert "memory" in table_names

def test_create_memory_api():
    with TestClient(app) as test_client:
        response = test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "正在学习 Agent 记忆 API",
                "category": "learning",
            },
        )

    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["user_id"] == "frank"
    assert data["content"] == "正在学习 Agent 记忆 API"
    assert data["category"] == "learning"
    assert "created_at" in data

def test_get_memories_api():
    with TestClient(app) as test_client:
        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "第一条记忆",
                "category": "learning",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "第二条记忆",
                "category": "learning",
            },
        )

        response = test_client.get("/memories")

    assert response.status_code == 200

    data = response.json()

    assert len(data) >= 2

    contents = [memory["content"] for memory in data]

    assert "第一条记忆" in contents
    assert "第二条记忆" in contents

def test_get_memory_by_id_api():
    with TestClient(app) as test_client:
        create_response = test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "查询单条记忆",
                "category": "learning",
            },
        )

        memory_id = create_response.json()["id"]

        response = test_client.get(f"/memories/{memory_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == memory_id
    assert data["user_id"] == "frank"
    assert data["content"] == "查询单条记忆"
    assert data["category"] == "learning"

def test_get_nonexistent_memory_returns_404():
    with TestClient(app) as test_client:
        response = test_client.get("/memories/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Memory not found"

def test_delete_memory_api():
    with TestClient(app) as test_client:
        create_response = test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "准备删除的记忆",
                "category": "learning",
            },
        )

        memory_id = create_response.json()["id"]

        delete_response = test_client.delete(f"/memories/{memory_id}")

        get_response = test_client.get(f"/memories/{memory_id}")

    assert delete_response.status_code == 200
    assert delete_response.json() == {"message": "Memory deleted"}

    assert get_response.status_code == 404

def test_update_memory_api():
    with TestClient(app) as test_client:
        create_response = test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "旧记忆内容",
                "category": "learning",
            },
        )

        memory_id = create_response.json()["id"]

        update_response = test_client.put(
            f"/memories/{memory_id}",
            json={
                "user_id": "frank",
                "content": "新记忆内容",
                "category": "updated",
            },
        )

    assert update_response.status_code == 200

    data = update_response.json()

    assert data["id"] == memory_id
    assert data["user_id"] == "frank"
    assert data["content"] == "新记忆内容"
    assert data["category"] == "updated"

def test_update_nonexistent_memory_returns_404():
    with TestClient(app) as test_client:
        response = test_client.put(
            "/memories/999",
            json={
                "user_id": "frank",
                "content": "不存在的记忆",
                "category": "learning",
            },
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Memory not found"

def test_get_memories_filter_by_user_id():
    with TestClient(app) as test_client:
        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "frank 的记忆",
                "category": "learning",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "alice",
                "content": "alice 的记忆",
                "category": "learning",
            },
        )

        response = test_client.get("/memories?user_id=frank")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == "frank"
    assert data[0]["content"] == "frank 的记忆"

def test_get_memories_filter_by_category():
    with TestClient(app) as test_client:
        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "学习类记忆",
                "category": "learning",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "偏好类记忆",
                "category": "preference",
            },
        )

        response = test_client.get("/memories?category=learning")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["category"] == "learning"
    assert data[0]["content"] == "学习类记忆"
def test_get_memories_filter_by_user_id_and_category():
    with TestClient(app) as test_client:
        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "Frank 的学习记忆",
                "category": "learning",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "Frank 的偏好记忆",
                "category": "preference",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "alice",
                "content": "Alice 的学习记忆",
                "category": "learning",
            },
        )

        response = test_client.get(
            "/memories?user_id=frank&category=learning"
        )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == "frank"
    assert data[0]["category"] == "learning"
    assert data[0]["content"] == "Frank 的学习记忆"

    
def test_get_memories_filter_by_user_id_and_category():
    with TestClient(app) as test_client:
        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "Frank 的学习记忆",
                "category": "learning",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "frank",
                "content": "Frank 的偏好记忆",
                "category": "preference",
            },
        )

        test_client.post(
            "/memories",
            json={
                "user_id": "alice",
                "content": "Alice 的学习记忆",
                "category": "learning",
            },
        )

        response = test_client.get(
            "/memories?user_id=frank&category=learning"
        )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == "frank"
    assert data[0]["category"] == "learning"
    assert data[0]["content"] == "Frank 的学习记忆"