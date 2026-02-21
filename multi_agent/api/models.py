from pydantic import BaseModel, Field


class StartStoryRequest(BaseModel):
    prompt: str = Field(min_length=5)


class StartStoryResponse(BaseModel):
    story: str
