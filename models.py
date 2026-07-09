from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


class MemoryBase(SQLModel):
    user_id: str = Field(
        min_length=1,
        max_length=50,
        index=True,
    )
    content: str = Field(
        min_length=1,
        max_length=500,
    )
    category: str = Field(
        default="general",
        min_length=1,
        max_length=50,
        index=True,
    )


class Memory(MemoryBase, table=True):
    id: int | None = Field(
        default=None,
        primary_key=True,
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class MemoryCreate(MemoryBase):
    pass