import json
from datetime import datetime, timezone
from typing import Any

from multi_agent.db.database import SQLiteDatabase


class AgentRepository:
    def __init__(self, database: SQLiteDatabase) -> None:
        self._database = database

    async def get_agent(self, agent_id: str) -> dict[str, Any] | None:
        row = await self._database.fetchone(
            """
            SELECT agent_id, name, type, owner_id, capabilities, created_at
            FROM agents
            WHERE agent_id = ?
            """,
            (agent_id,),
        )
        if row is None:
            return None
        return {
            "agent_id": row["agent_id"],
            "name": row["name"],
            "type": row["type"],
            "owner_id": row["owner_id"],
            "capabilities": json.loads(row["capabilities"]),
            "created_at": row["created_at"],
        }

    async def upsert_agent(
        self,
        agent_id: str,
        name: str,
        agent_type: str,
        owner_id: str,
        capabilities: list[str],
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        await self._database.execute(
            """
            INSERT INTO agents(agent_id, name, type, owner_id, capabilities, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(agent_id) DO UPDATE SET
                name = excluded.name,
                type = excluded.type,
                owner_id = excluded.owner_id,
                capabilities = excluded.capabilities
            """,
            (agent_id, name, agent_type, owner_id, json.dumps(capabilities), now),
        )

