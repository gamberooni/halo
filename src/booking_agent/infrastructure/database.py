from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import AsyncAdaptedQueuePool, NullPool
from dataclasses import dataclass, field


@dataclass
class Database:
    dsn: str
    _engine: AsyncEngine | None = field(init=False, default=None)
    _session_factory: async_sessionmaker[AsyncSession] | None = field(
        init=False, default=None
    )

    def connect(self, *, use_null_pool: bool = False) -> None:
        poolclass = NullPool if use_null_pool else AsyncAdaptedQueuePool
        self._engine = create_async_engine(
            self.dsn,
            pool_pre_ping=not use_null_pool,
            poolclass=poolclass,
        )
        self._session_factory = async_sessionmaker(self._engine, expire_on_commit=False)

    @property
    def engine(self) -> AsyncEngine:
        assert self._engine is not None, "Database.connect() must be called first."
        return self._engine

    def session(self) -> AsyncSession:
        assert self._session_factory is not None, (
            "Database.connect() must be called first."
        )
        return self._session_factory()

    async def close(self) -> None:
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
