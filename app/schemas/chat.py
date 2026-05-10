from pydantic import BaseModel
from typing import Optional


class ChatMessageRequest(BaseModel):
    session_id: Optional[str] = None
    content: str


class ChatMessageResponse(BaseModel):
    session_id: str
    message_id: str
    content: str
    tokens: Optional[int]
