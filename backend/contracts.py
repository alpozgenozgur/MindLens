from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Psychologist = Literal["freud", "jung", "rogers"]
Language = Literal["en", "tr"]
Intent = Literal[
    "casual_chat", "personal_reflection", "practical_advice", "theory_explanation",
    "perspective_comparison", "safety_response",
]
Safety = Literal["urgent", "immediate_danger", "self_harm", "serious_concern", "unusual_beliefs", "memory"]


class Route(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary: Intent
    secondary: list[Intent] = Field(default_factory=list, max_length=3)
    retrieve: bool
    safety: Safety | None = None

    @model_validator(mode="after")
    def validate_safety(self):
        if self.primary == "safety_response":
            if not self.safety or self.retrieve:
                raise ValueError("Safety responses require a subtype and bypass retrieval.")
        elif self.safety:
            raise ValueError("Only safety responses may carry a safety subtype.")
        return self


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    session_id: UUID | None = None
    request_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    psychologist: Psychologist = "freud"
    language: Language | None = None
    reset_language: bool = False
    compare: list[Psychologist] | None = Field(default=None, min_length=2, max_length=3)

    @field_validator("compare")
    @classmethod
    def unique_perspectives(cls, value):
        if value and len(set(value)) != len(value):
            raise ValueError("Choose distinct perspectives.")
        return value


class Citation(BaseModel):
    id: str
    title: str
    url: str


class PassageReference(BaseModel):
    chunk_id: str
    title: str
    section: str
    sources: list[Citation]


class Reply(BaseModel):
    psychologist: Psychologist | None
    text: str
    passages: list[PassageReference] = Field(default_factory=list)
    retrieved_ids: list[str] = Field(default_factory=list)
    retrieval_engine: str | None = None
    notice: Literal["local_lookup", "provider_missing", "retrieval_unavailable"] | None = None


class ChatResponse(BaseModel):
    session_id: UUID
    language: Language
    preference: Language | None = None
    route: Route
    replies: list[Reply]
    comparison: str | None = None
    mode: Literal["provider", "local", "safety"]
