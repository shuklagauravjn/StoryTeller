from contextlib import asynccontextmanager

from fastapi import FastAPI

from multi_agent.agents.registry import AgentRegistry
from multi_agent.agents.story_writer import StoryWriterAgent
from multi_agent.agents.user_assistant import UserAssistantAgent
from multi_agent.api.routes import router as story_router
from multi_agent.auth.oidc import OIDCAuthenticator
from multi_agent.config import get_settings
from multi_agent.db.database import SQLiteDatabase
from multi_agent.db.init_db import init_db
from multi_agent.llm.lm_studio_client import LMStudioClient
from multi_agent.logging.conversation_logger import ConversationLogger
from multi_agent.orchestration.story_orchestrator import StoryOrchestrator
from multi_agent.repository.agent_repository import AgentRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    database = SQLiteDatabase(settings.database_path)
    await database.connect()
    await init_db(database)

    agent_repository = AgentRepository(database)
    conversation_logger = ConversationLogger(settings.logs_dir)
    llm_client = LMStudioClient(settings)
    authenticator = OIDCAuthenticator(settings)

    agents = [
        UserAssistantAgent(agent_repository=agent_repository),
        StoryWriterAgent(
            agent_repository=agent_repository,
            llm_client=llm_client,
            conversation_logger=conversation_logger,
        ),
    ]

    registry = AgentRegistry(agents)
    orchestrator = StoryOrchestrator(registry=registry, logger=conversation_logger, settings=settings)

    app.state.settings = settings
    app.state.database = database
    app.state.authenticator = authenticator
    app.state.story_orchestrator = orchestrator
    app.state.agent_registry = registry

    yield
    await database.close()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.include_router(story_router)
    return app


app = create_app()

