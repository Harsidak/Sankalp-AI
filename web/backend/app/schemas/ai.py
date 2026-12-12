from typing import Literal

from pydantic import BaseModel, Field


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10000)


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=10000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=20)
