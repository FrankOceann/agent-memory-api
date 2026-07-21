from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select

import database
from models import Memory, MemoryCreate


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.create_db_and_tables()
    yield


app = FastAPI(
    title="Agent Memory API",
    lifespan=lifespan,
)


@app.get("/")
def read_root():
    return {"message": "Agent Memory API"}

@app.post("/memories", status_code=201)
def create_memory(
    memory_data: MemoryCreate,
    session: Annotated[Session, Depends(database.get_session)],
):
    memory = Memory.model_validate(memory_data)

    session.add(memory)
    session.commit()
    session.refresh(memory)

    return memory

@app.get("/memories")
def get_memories(
    session: Annotated[Session, Depends(database.get_session)],
    user_id: str | None = None,
    category: str | None = None,
):
    statement = select(Memory)

    if user_id is not None:
        statement = statement.where(Memory.user_id == user_id)

    if category is not None:
        statement = statement.where(Memory.category == category)

    memories = session.exec(statement).all()

    return memories

@app.get("/memories/{memory_id}")
def get_memory(
    memory_id: int,
    session: Annotated[Session, Depends(database.get_session)],
):
    memory = session.get(Memory, memory_id)

    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory not found",
        )

    return memory

@app.delete("/memories/{memory_id}")
def delete_memory(
    memory_id: int,
    session: Annotated[Session, Depends(database.get_session)],
):
    memory = session.get(Memory, memory_id)

    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory not found",
        )

    session.delete(memory)
    session.commit()

    return {"message": "Memory deleted"}

@app.put("/memories/{memory_id}")
def update_memory(
    memory_id: int,
    memory_data: MemoryCreate,
    session: Annotated[Session, Depends(database.get_session)],
):
    memory = session.get(Memory, memory_id)

    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory not found",
        )

    memory.user_id = memory_data.user_id
    memory.content = memory_data.content
    memory.category = memory_data.category

    session.add(memory)
    session.commit()
    session.refresh(memory)

    return memory