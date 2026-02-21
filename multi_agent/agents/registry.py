from typing import Iterable

from multi_agent.agents.base import BaseAgent


class AgentRegistry:
    def __init__(self, agents: Iterable[BaseAgent]) -> None:
        self._agents_by_id = {agent.agent_id: agent for agent in agents}

    def get(self, agent_id: str) -> BaseAgent:
        agent = self._agents_by_id.get(agent_id)
        if agent is None:
            raise KeyError(f"Agent '{agent_id}' is not registered.")
        return agent

    def get_by_capability(self, capability: str) -> BaseAgent:
        for agent in self._agents_by_id.values():
            if capability in agent.capabilities:
                return agent
        raise KeyError(f"No agent found for capability '{capability}'.")

    def all_agents(self) -> list[BaseAgent]:
        return list(self._agents_by_id.values())

