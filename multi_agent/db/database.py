import asyncio
import sqlite3
from pathlib import Path
from typing import Any


class SQLiteDatabase:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._lock = asyncio.Lock()
        self._connection: sqlite3.Connection | None = None

    async def connect(self) -> None:
        async with self._lock:
            if self._connection is not None:
                return

            path = Path(self._db_path)
            path.parent.mkdir(parents=True, exist_ok=True)

            def _open() -> sqlite3.Connection:
                conn = sqlite3.connect(path, check_same_thread=False)
                conn.row_factory = sqlite3.Row
                return conn

            self._connection = await asyncio.to_thread(_open)

    async def close(self) -> None:
        async with self._lock:
            if self._connection is None:
                return
            conn = self._connection
            self._connection = None
            await asyncio.to_thread(conn.close)

    async def execute(self, query: str, params: tuple[Any, ...] = ()) -> None:
        conn = self._require_connection()
        await asyncio.to_thread(conn.execute, query, params)
        await asyncio.to_thread(conn.commit)

    async def fetchone(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
        conn = self._require_connection()

        def _fetch() -> sqlite3.Row | None:
            cursor = conn.execute(query, params)
            return cursor.fetchone()

        return await asyncio.to_thread(_fetch)

    async def fetchall(self, query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        conn = self._require_connection()

        def _fetch() -> list[sqlite3.Row]:
            cursor = conn.execute(query, params)
            return cursor.fetchall()

        return await asyncio.to_thread(_fetch)

    def _require_connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("Database is not connected. Call connect() first.")
        return self._connection

