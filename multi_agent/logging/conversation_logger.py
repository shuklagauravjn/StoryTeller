import asyncio
from pathlib import Path

from multi_agent.agents.models import AgentMessage


class ConversationLogger:
    def __init__(self, logs_dir: str) -> None:
        self._logs_dir = Path(logs_dir)
        self._logs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    async def append(self, message: AgentMessage) -> None:
        log_path = self._logs_dir / f"{message.conversation_id}.log"
        block = (
            f"[{message.timestamp.isoformat()}] {message.sender} -> {message.receiver}\n"
            f"TYPE: {message.message_type}\n"
            "CONTENT:\n"
            f"{message.content}\n"
            "-----------------------------------\n"
        )
        async with self._lock:
            await asyncio.to_thread(self._write, log_path, block)

    @staticmethod
    def _write(path: Path, content: str) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(content)

