from fastapi import APIRouter, Depends, HTTPException, Request, status

from multi_agent.api.dependencies import get_current_identity
from multi_agent.api.models import StartStoryRequest, StartStoryResponse
from multi_agent.auth.models import AuthenticatedIdentity

router = APIRouter(prefix="/story", tags=["story"])


@router.post("/start", response_model=StartStoryResponse)
async def start_story(
    payload: StartStoryRequest,
    request: Request,
    identity: AuthenticatedIdentity = Depends(get_current_identity),
) -> StartStoryResponse:
    try:
        _, story = await request.app.state.story_orchestrator.start(
            user_id=identity.subject,
            prompt=payload.prompt,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return StartStoryResponse(story=story)
