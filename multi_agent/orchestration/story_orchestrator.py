import json
from datetime import datetime, timezone
from uuid import uuid4

from multi_agent.agents.models import AgentMessage
from multi_agent.agents.registry import AgentRegistry
from multi_agent.agents.story_writer import StoryWriterAgent
from multi_agent.agents.user_assistant import UserAssistantAgent
from multi_agent.config import Settings
from multi_agent.logging.conversation_logger import ConversationLogger


class StoryOrchestrator:
    def __init__(self, registry: AgentRegistry, logger: ConversationLogger, settings: Settings) -> None:
        self._registry = registry
        self._logger = logger
        self._settings = settings

    async def start(self, user_id: str, prompt: str) -> tuple[str, str]:
        conversation_id = str(uuid4())

        assistant = self._registry.get_by_capability("user_assistance")
        writer = self._registry.get_by_capability("story_writing")

        if not isinstance(assistant, UserAssistantAgent):
            raise RuntimeError("Agent for user_assistance must be UserAssistantAgent.")
        if not isinstance(writer, StoryWriterAgent):
            raise RuntimeError("Agent for story_writing must be StoryWriterAgent.")

        await assistant.ensure_registered(owner_id=user_id)
        await writer.ensure_registered(owner_id=user_id)

        await self._log(
            AgentMessage(
                conversation_id=conversation_id,
                sender=user_id,
                receiver=assistant.agent_id,
                message_type="USER_INPUT",
                content=prompt,
                timestamp=datetime.now(timezone.utc),
            )
        )

        question, answer, genre = await assistant.ask_genre(conversation_id=conversation_id, prompt=prompt)
        await self._log(question)
        await self._log(answer)

        request_payload = assistant.build_story_request(prompt=prompt, genre=genre)
        request_message = AgentMessage(
            conversation_id=conversation_id,
            sender=assistant.agent_id,
            receiver=writer.agent_id,
            message_type="STORY_REQUEST",
            content=request_payload,
            timestamp=datetime.now(timezone.utc),
        )
        await self._log(request_message)

        draft_message = await writer.handle_message(request_message)
        await self._log(draft_message)

        approved, feedback = assistant.evaluate_story(draft_message.content)
        evaluation_message = AgentMessage(
            conversation_id=conversation_id,
            sender=assistant.agent_id,
            receiver=writer.agent_id,
            message_type="EVALUATION",
            content=feedback if not approved else "Draft approved.",
            timestamp=datetime.now(timezone.utc),
        )
        await self._log(evaluation_message)

        attempts = 0
        current_story = draft_message.content

        while not approved and attempts < self._settings.max_rewrite_attempts:
            attempts += 1
            rewrite_payload = assistant.build_rewrite_request(prompt, genre, feedback)
            rewrite_message = AgentMessage(
                conversation_id=conversation_id,
                sender=assistant.agent_id,
                receiver=writer.agent_id,
                message_type="REWRITE_REQUEST",
                content=rewrite_payload,
                timestamp=datetime.now(timezone.utc),
            )
            await self._log(rewrite_message)
            rewritten = await writer.handle_message(rewrite_message)
            await self._log(rewritten)
            current_story = rewritten.content

            approved, feedback = assistant.evaluate_story(current_story)
            evaluation_message = AgentMessage(
                conversation_id=conversation_id,
                sender=assistant.agent_id,
                receiver=writer.agent_id,
                message_type="EVALUATION",
                content=feedback if not approved else "Rewrite approved.",
                timestamp=datetime.now(timezone.utc),
            )
            await self._log(evaluation_message)

        final_payload = json.dumps(
            {"approved": approved, "attempts": attempts, "story": current_story},
            ensure_ascii=True,
        )
        final_message = AgentMessage(
            conversation_id=conversation_id,
            sender=assistant.agent_id,
            receiver=user_id,
            message_type="FINAL_STORY",
            content=final_payload,
            timestamp=datetime.now(timezone.utc),
        )
        await self._log(final_message)

        return conversation_id, current_story

    async def _log(self, message: AgentMessage) -> None:
        await self._logger.append(message)

