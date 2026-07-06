# Agent Memory API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tested FastAPI API that persists Agent memories in SQLite through SQLModel.

**Architecture:** FastAPI routes validate HTTP data and receive a SQLModel `Session` through dependency injection. SQLModel classes separate request, table, update, and response responsibilities; tests replace the production session with a temporary SQLite database.

**Tech Stack:** Python 3.10+, FastAPI, SQLModel, SQLite, pytest, FastAPI TestClient

---

## File Structure

- `.gitignore`: excludes the virtual environment, caches, environment files, and SQLite runtime files.
- `requirements.txt`: records runtime and test dependencies.
- `models.py`: defines request, update, table, and public response models.
- `database.py`: creates the engine, tables, and request-scoped sessions.
- `main.py`: defines application startup and HTTP endpoints.
- `test_main.py`: verifies behavior using an isolated temporary database.
- `README.md`: explains setup, routes, architecture, and tests.

### Task 1: Project Environment and Health Endpoint

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `main.py`
- Create: `test_main.py`

- [ ] **Step 1: Create and activate the virtual environment**

```bat
python -m venv .venv
.venv\Scripts\activate
```

Expected prompt prefix: `(.venv)`.

- [ ] **Step 2: Create `requirements.txt`**

```text
fastapi[standard]
sqlmodel
pytest
```

- [ ] **Step 3: Install dependencies**

```bat
python -m pip install -r requirements.txt
```

Expected: command exits successfully and installs FastAPI, SQLModel, and pytest.

- [ ] **Step 4: Create `.gitignore`**

```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.env
.env.*
!.env.example
*.db
*.db-journal
*.db-wal
*.db-shm
```

- [ ] **Step 5: Write the first failing test in `test_main.py`**

```python
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_read_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Agent Memory API"}
```

- [ ] **Step 6: Run the test and verify it fails**

```bat
python -m pytest test_main.py::test_read_root -v
```

Expected: collection fails because `main.py` does not yet provide `app`, or the route returns `404`.

- [ ] **Step 7: Add the minimal application to `main.py`**

```python
from fastapi import FastAPI


app = FastAPI(title="Agent Memory API")


@app.get("/")
def read_root():
    return {"message": "Agent Memory API"}
```

- [ ] **Step 8: Run the test and verify it passes**

```bat
python -m pytest -q
```

Expected: `1 passed`.

- [ ] **Step 9: Commit the project scaffold**

```bat
git add .gitignore requirements.txt main.py test_main.py
git commit -m "build: scaffold agent memory API"
```

### Task 2: SQLModel Models and Database Session

**Files:**
- Create: `models.py`
- Create: `database.py`
- Modify: `test_main.py`

- [ ] **Step 1: Add a failing model test to `test_main.py`**

```python
from models import MemoryCreate


def test_memory_create_model():
    memory = MemoryCreate(
        user_id="frank",
        content="正在学习 SQLModel",
        category="learning",
    )

    assert memory.user_id == "frank"
    assert memory.category == "learning"
```

- [ ] **Step 2: Run the model test and verify it fails**

```bat
python -m pytest test_main.py::test_memory_create_model -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'models'`.

- [ ] **Step 3: Create `models.py`**

```python
from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class MemoryBase(SQLModel):
    user_id: str = Field(min_length=1, max_length=50, index=True)
    content: str = Field(min_length=1, max_length=500)
    category: str = Field(default="general", min_length=1, max_length=50, index=True)


class Memory(MemoryBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class MemoryCreate(MemoryBase):
    pass


class MemoryUpdate(SQLModel):
    content: str | None = Field(default=None, min_length=1, max_length=500)
    category: str | None = Field(default=None, min_length=1, max_length=50)


class MemoryPublic(MemoryBase):
    id: int
    created_at: datetime
```

- [ ] **Step 4: Run the model test and verify it passes**

```bat
python -m pytest test_main.py::test_memory_create_model -v
```

Expected: PASS.

- [ ] **Step 5: Create `database.py`**

```python
from collections.abc import Generator

from sqlmodel import Session, SQLModel, create_engine

from models import Memory


DATABASE_URL = "sqlite:///memories.db"
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)


def create_db_and_tables():
    # Importing Memory registers its table in SQLModel metadata.
    _ = Memory
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
```

- [ ] **Step 6: Commit the model and database foundation**

```bat
git add models.py database.py test_main.py
git commit -m "feat: add memory model and database session"
```

### Task 3: Isolated Test Database and Startup

**Files:**
- Modify: `main.py`
- Modify: `test_main.py`

- [ ] **Step 1: Replace `test_main.py` setup with an isolated client fixture**

Keep existing tests and replace the global `client` with:

```python
import pytest
from sqlalchemy import inspect
from fastapi.testclient import TestClient
from sqlmodel import Session, create_engine

import database
from main import app


@pytest.fixture
def test_engine(tmp_path):
    test_database = tmp_path / "test_memories.db"
    engine = create_engine(
        f"sqlite:///{test_database}",
        connect_args={"check_same_thread": False},
    )

    yield engine
    engine.dispose()


@pytest.fixture
def client(test_engine, monkeypatch):
    monkeypatch.setattr(database, "engine", test_engine)

    def get_test_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[database.get_session] = get_test_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
```

Change `test_read_root()` to accept `client`:

```python
def test_read_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Agent Memory API"}
```

- [ ] **Step 2: Add a failing startup test**

```python
def test_startup_creates_memories_table(client, test_engine):
    table_names = inspect(test_engine).get_table_names()

    assert "memory" in table_names
```

- [ ] **Step 3: Run the startup test and verify it fails**

```bat
python -m pytest test_main.py::test_startup_creates_memories_table -v
```

Expected: FAIL because the FastAPI application does not run table creation during startup yet.

- [ ] **Step 4: Add application startup to `main.py`**

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

import database


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.create_db_and_tables()
    yield


app = FastAPI(title="Agent Memory API", lifespan=lifespan)
```

Keep the existing root route below this code.

- [ ] **Step 5: Run all tests**

```bat
python -m pytest -q
```

Expected: all current tests pass and no `memories.db` data is used by API tests.

- [ ] **Step 6: Commit isolated database setup**

```bat
git add main.py test_main.py
git commit -m "test: isolate SQLModel database"
```

### Task 4: Create and List Memories

**Files:**
- Modify: `main.py`
- Modify: `test_main.py`

- [ ] **Step 1: Add failing create and list tests**

```python
def test_create_memory(client):
    response = client.post(
        "/memories",
        json={
            "user_id": "frank",
            "content": "正在学习 SQLModel",
            "category": "learning",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["user_id"] == "frank"
    assert data["content"] == "正在学习 SQLModel"


def test_list_memories_with_filters(client):
    client.post(
        "/memories",
        json={"user_id": "frank", "content": "学习 ORM", "category": "learning"},
    )
    client.post(
        "/memories",
        json={"user_id": "alice", "content": "喜欢简洁回答", "category": "preference"},
    )

    response = client.get("/memories", params={"user_id": "frank"})

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["content"] == "学习 ORM"
```

- [ ] **Step 2: Run both tests and verify they fail with `404`**

```bat
python -m pytest test_main.py::test_create_memory test_main.py::test_list_memories_with_filters -v
```

- [ ] **Step 3: Add imports and endpoints to `main.py`**

```python
from fastapi import Depends, FastAPI, status
from sqlmodel import Session, select

from models import Memory, MemoryCreate, MemoryPublic
```

Add below the root route:

```python
@app.post(
    "/memories",
    response_model=MemoryPublic,
    status_code=status.HTTP_201_CREATED,
)
def create_memory(
    memory_data: MemoryCreate,
    session: Session = Depends(database.get_session),
):
    memory = Memory.model_validate(memory_data)
    session.add(memory)
    session.commit()
    session.refresh(memory)
    return memory


@app.get("/memories", response_model=list[MemoryPublic])
def read_memories(
    user_id: str | None = None,
    category: str | None = None,
    session: Session = Depends(database.get_session),
):
    statement = select(Memory)

    if user_id is not None:
        statement = statement.where(Memory.user_id == user_id)
    if category is not None:
        statement = statement.where(Memory.category == category)

    return session.exec(statement.order_by(Memory.id)).all()
```

- [ ] **Step 4: Run all tests**

```bat
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 5: Commit create and list endpoints**

```bat
git add main.py test_main.py
git commit -m "feat: create and list memories"
```

### Task 5: Read and Update One Memory

**Files:**
- Modify: `main.py`
- Modify: `test_main.py`

- [ ] **Step 1: Add failing read and update tests**

```python
def test_read_memory_by_id(client):
    created = client.post(
        "/memories",
        json={"user_id": "frank", "content": "学习 Session", "category": "learning"},
    ).json()

    response = client.get(f"/memories/{created['id']}")

    assert response.status_code == 200
    assert response.json()["content"] == "学习 Session"


def test_update_memory(client):
    created = client.post(
        "/memories",
        json={"user_id": "frank", "content": "旧内容", "category": "general"},
    ).json()

    response = client.put(
        f"/memories/{created['id']}",
        json={"content": "新内容", "category": "learning"},
    )

    assert response.status_code == 200
    assert response.json()["content"] == "新内容"
    assert response.json()["category"] == "learning"


def test_read_nonexistent_memory(client):
    response = client.get("/memories/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "记忆不存在"}
```

- [ ] **Step 2: Run the tests and verify they fail**

```bat
python -m pytest test_main.py::test_read_memory_by_id test_main.py::test_update_memory test_main.py::test_read_nonexistent_memory -v
```

- [ ] **Step 3: Add imports and endpoints to `main.py`**

Add `HTTPException` to the FastAPI imports and `MemoryUpdate` to the model imports, then add:

```python
@app.get("/memories/{memory_id}", response_model=MemoryPublic)
def read_memory(
    memory_id: int,
    session: Session = Depends(database.get_session),
):
    memory = session.get(Memory, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="记忆不存在")
    return memory


@app.put("/memories/{memory_id}", response_model=MemoryPublic)
def update_memory(
    memory_id: int,
    memory_data: MemoryUpdate,
    session: Session = Depends(database.get_session),
):
    memory = session.get(Memory, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="记忆不存在")

    memory.sqlmodel_update(
        memory_data.model_dump(exclude_unset=True, exclude_none=True)
    )
    session.add(memory)
    session.commit()
    session.refresh(memory)
    return memory
```

- [ ] **Step 4: Run all tests**

```bat
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 5: Commit read and update endpoints**

```bat
git add main.py test_main.py
git commit -m "feat: read and update memories"
```

### Task 6: Delete and Count Memories

**Files:**
- Modify: `main.py`
- Modify: `test_main.py`

- [ ] **Step 1: Add failing delete and count tests**

```python
def test_delete_memory(client):
    created = client.post(
        "/memories",
        json={"user_id": "frank", "content": "待删除", "category": "general"},
    ).json()

    response = client.delete(f"/memories/{created['id']}")

    assert response.status_code == 204
    assert client.get(f"/memories/{created['id']}").status_code == 404


def test_count_memories_by_user(client):
    client.post(
        "/memories",
        json={"user_id": "frank", "content": "第一条", "category": "learning"},
    )
    client.post(
        "/memories",
        json={"user_id": "frank", "content": "第二条", "category": "learning"},
    )
    client.post(
        "/memories",
        json={"user_id": "alice", "content": "第三条", "category": "general"},
    )

    response = client.get("/memory-count", params={"user_id": "frank"})

    assert response.status_code == 200
    assert response.json() == {"count": 2}
```

- [ ] **Step 2: Run the tests and verify they fail**

```bat
python -m pytest test_main.py::test_delete_memory test_main.py::test_count_memories_by_user -v
```

- [ ] **Step 3: Add imports and endpoints to `main.py`**

Add `Response` to the FastAPI imports and `func` to the SQLModel imports, then add:

```python
@app.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: int,
    session: Session = Depends(database.get_session),
):
    memory = session.get(Memory, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="记忆不存在")

    session.delete(memory)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/memory-count")
def count_memories(
    user_id: str | None = None,
    session: Session = Depends(database.get_session),
):
    statement = select(func.count()).select_from(Memory)
    if user_id is not None:
        statement = statement.where(Memory.user_id == user_id)

    return {"count": session.exec(statement).one()}
```

- [ ] **Step 4: Run all tests**

```bat
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 5: Commit delete and count endpoints**

```bat
git add main.py test_main.py
git commit -m "feat: delete and count memories"
```

### Task 7: Validation and Persistence Verification

**Files:**
- Modify: `test_main.py`

- [ ] **Step 1: Add validation tests**

```python
def test_create_memory_rejects_empty_content(client):
    response = client.post(
        "/memories",
        json={"user_id": "frank", "content": "", "category": "learning"},
    )

    assert response.status_code == 422


def test_update_nonexistent_memory(client):
    response = client.put(
        "/memories/999",
        json={"content": "新内容"},
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "记忆不存在"}
```

- [ ] **Step 2: Add a database persistence test**

```python
from models import Memory


def test_created_memory_is_saved_in_database(client, test_engine):
    created = client.post(
        "/memories",
        json={"user_id": "frank", "content": "持久化内容", "category": "learning"},
    ).json()

    with Session(test_engine) as session:
        saved_memory = session.get(Memory, created["id"])

    assert saved_memory is not None
    assert saved_memory.content == "持久化内容"
```

- [ ] **Step 3: Run the full suite**

```bat
python -m pytest -q
```

Expected: all tests pass.

- [ ] **Step 4: Commit validation and persistence tests**

```bat
git add test_main.py
git commit -m "test: cover validation and persistence"
```

### Task 8: Documentation and Final Verification

**Files:**
- Create: `README.md`
- Modify: `requirements.txt`

- [ ] **Step 1: Freeze the installed dependencies**

```bat
python -m pip freeze > requirements.txt
```

- [ ] **Step 2: Create `README.md`**

````markdown
# Agent Memory API

A FastAPI learning project that stores long-term Agent memories with SQLModel and SQLite.

## Features

- Create, list, filter, read, update, delete, and count memories
- SQLModel ORM and request-scoped sessions
- SQLite persistence across server restarts
- Isolated pytest database

## Run

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
fastapi dev main.py
```

Open `http://127.0.0.1:8000/docs`.

## Test

```bat
python -m pytest -q
```
````

- [ ] **Step 3: Run the complete test suite**

```bat
python -m pytest -q
```

Expected: every test passes.

- [ ] **Step 4: Verify ignored files and repository status**

```bat
git status --short
git check-ignore .venv memories.db
```

Expected: `.venv` and `memories.db` are ignored; only intended source and documentation changes appear.

- [ ] **Step 5: Commit project documentation**

```bat
git add README.md requirements.txt
git commit -m "docs: document agent memory API"
```

- [ ] **Step 6: Review the final history**

```bat
git log --oneline --decorate -8
```

Expected: small commits exist for scaffold, models, isolated tests, CRUD endpoints, validation, and documentation.
