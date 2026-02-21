import json
from datetime import datetime, timezone

from multi_agent.agents.base import BaseAgent
from multi_agent.agents.models import AgentMessage
from multi_agent.repository.agent_repository import AgentRepository


class UserAssistantAgent(BaseAgent):
    name = "user_assistant_agent"
    type = "assistant"
    capabilities = ["user_assistance", "story_review"]

    def __init__(self, agent_repository: AgentRepository) -> None:
        super().__init__(agent_repository)
        self._allowed_genres = {"comic", "thriller", "drama"}

    async def handle_message(self, message: AgentMessage) -> AgentMessage:
        # This agent is orchestrated through explicit helper methods.
        return AgentMessage(
            conversation_id=message.conversation_id,
            sender=self.agent_id,
            receiver=message.sender,
            message_type="ACK",
            content="Handled.",
            timestamp=datetime.now(timezone.utc),
        )

    async def ask_genre(self, conversation_id: str, prompt: str) -> tuple[AgentMessage, AgentMessage, str]:
        question = AgentMessage(
            conversation_id=conversation_id,
            sender=self.agent_id,
            receiver="user",
            message_type="CLARIFICATION_QUESTION",
            content="What genre should this be? (comic / thriller / drama)",
            timestamp=datetime.now(timezone.utc),
        )
        inferred_genre = self._infer_genre(prompt)
        answer = AgentMessage(
            conversation_id=conversation_id,
            sender="user",
            receiver=self.agent_id,
            message_type="CLARIFICATION_ANSWER",
            content=inferred_genre,
            timestamp=datetime.now(timezone.utc),
        )
        return question, answer, inferred_genre

    def build_story_request(self, prompt: str, genre: str) -> str:
        return json.dumps({"prompt": prompt, "genre": genre}, ensure_ascii=True)

    def evaluate_story(self, story: str) -> tuple[bool, str]:
        stripped = story.strip().lower()
        if len(story.strip()) < 300:
            return False, "Draft too short. Expand plot, character motivations, and ending."
        if any(token in stripped for token in ["i cannot", "i can't", "as an ai"]):
            return False, "Draft is meta. Return only in-world narrative."
        return True, "Approved"

    def build_rewrite_request(self, original_prompt: str, genre: str, feedback: str) -> str:
        return json.dumps(
            {
                "prompt": original_prompt,
                "genre": genre,
                "rewrite_feedback": feedback,
            },
            ensure_ascii=True,
        )

    def _infer_genre(self, prompt: str) -> str:
        lower_prompt = prompt.lower()
        for genre in self._allowed_genres:
            if genre in lower_prompt:
                return genre
        if any(word in lower_prompt for word in ["mystery", "crime", "suspense", "dark"]):
            return "thriller"
        if any(word in lower_prompt for word in ["funny", "humor", "satire", "joke"]):
            return "comic"
        return "drama"

