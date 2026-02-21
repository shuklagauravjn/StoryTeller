from datetime import datetime

from pydantic import BaseModel


class AgentMessage(BaseModel):
    conversation_id: str
    sender: str
    receiver: str
    message_type: str
    content: str
    timestamp: datetime

