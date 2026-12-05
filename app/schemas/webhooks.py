from typing import Any

from pydantic import BaseModel, Field


class WebhookEventRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=80)
    event_type: str = Field(..., min_length=1, max_length=80)
    payload: dict[str, Any] = Field(default_factory=dict)


class WebhookAcceptedResponse(BaseModel):
    status: str = "accepted"
    source: str
    event_type: str
    queued_async: bool = True