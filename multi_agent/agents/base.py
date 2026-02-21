from abc import ABC, abstractmethod
from datetime import datetime, timezone

from multi_agent.agents.models import AgentMessage
from multi_agent.repository.agent_repository import AgentRepository


class BaseAgent(ABC):
    name: str = "base-agent"
    type: str = "base"
    capabilities: list[str] = []

    def __init__(self, agent_repository: AgentRepository) -> None:
        self._agent_repository = agent_repository

    @property
    def agent_id(self) -> str:
        return self.name

    async def ensure_registered(self, owner_id: str) -> None:
        existing = await self._agent_repository.get_agent(self.agent_id)
        if existing:
            return
        await self._agent_repository.upsert_agent(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.type,
            owner_id=owner_id,
            capabilities=self.capabilities,
        )

    def build_message(
        self,
        conversation_id: str,
        receiver: str,
        message_type: str,
        content: str,
    ) -> AgentMessage:
        return AgentMessage(
            conversation_id=conversation_id,
            sender=self.agent_id,
            receiver=receiver,
            message_type=message_type,
            content=content,
            timestamp=datetime.now(timezone.utc),
        )

    @abstractmethod
    async def handle_message(self, message: AgentMessage) -> AgentMessage:
        raise NotImplementedError

