from multi_agent.db.database import SQLiteDatabase


CREATE_AGENTS_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS agents (
    agent_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    capabilities TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


async def init_db(database: SQLiteDatabase) -> None:
    await database.execute(CREATE_AGENTS_TABLE_SQL)

