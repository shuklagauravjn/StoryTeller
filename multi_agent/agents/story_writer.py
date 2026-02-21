from datetime import datetime, timezone

from multi_agent.agents.base import BaseAgent
from multi_agent.agents.models import AgentMessage
from multi_agent.llm.lm_studio_client import LMStudioClient
from multi_agent.logging.conversation_logger import ConversationLogger
from multi_agent.repository.agent_repository import AgentRepository


class StoryWriterAgent(BaseAgent):
    name = "story_writer_agent"
    type = "story-writer"
    capabilities = ["story_writing"]

    def __init__(
        self,
        agent_repository: AgentRepository,
        llm_client: LMStudioClient,
        conversation_logger: ConversationLogger,
    ) -> None:
        super().__init__(agent_repository)
        self._llm_client = llm_client
        self._conversation_logger = conversation_logger

    async def handle_message(self, message: AgentMessage) -> AgentMessage:
        prompt = (
            "You are a storytelling specialist. Generate only the story text, no analysis.\n"
            f"Request:\n{message.content}"
        )
        llm_prompt_message = AgentMessage(
            conversation_id=message.conversation_id,
            sender=self.agent_id,
            receiver="lm_studio",
            message_type="LLM_PROMPT",
            content=prompt,
            timestamp=datetime.now(timezone.utc),
        )
        await self._conversation_logger.append(llm_prompt_message)

        # Some local model templates only support user/assistant roles.
        story = await self._llm_client.generate([{"role": "user", "content": f"{prompt}\n\nReturn only the story output."}])

        llm_response_message = AgentMessage(
            conversation_id=message.conversation_id,
            sender="lm_studio",
            receiver=self.agent_id,
            message_type="LLM_RESPONSE",
            content=story,
            timestamp=datetime.now(timezone.utc),
        )
        await self._conversation_logger.append(llm_response_message)

        return AgentMessage(
            conversation_id=message.conversation_id,
            sender=self.agent_id,
            receiver=message.sender,
            message_type="STORY_DRAFT",
            content=story,
            timestamp=datetime.now(timezone.utc),
        )
