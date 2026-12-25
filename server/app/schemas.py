from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PersonalizationMode = Literal[
    "zero_context", "objective_first", "personalised", "challenge_me"
]
SessionMode = Literal["demo", "multi_model", "single_model", "manual"]
Locale = Literal["zh", "en"]


def _clean_required(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} cannot be empty")
    return cleaned


class PersonalizationProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: PersonalizationMode = "objective_first"
    preferences: list[str] = Field(default_factory=list, max_length=20)
    background: list[str] = Field(default_factory=list, max_length=20)
    hard_constraints: list[str] = Field(default_factory=list, max_length=20)
    priorities: list[str] = Field(default_factory=list, max_length=20)
    current_stance: str = Field(default="", max_length=2000)
    consent_to_use: bool = False
    updated_at: str = ""

    @field_validator(
        "preferences",
        "background",
        "hard_constraints",
        "priorities",
        mode="before",
    )
    @classmethod
    def clean_lists(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            value = [part.strip() for part in value.splitlines() if part.strip()]
        if not isinstance(value, list):
            raise ValueError("must be a list of strings")
        cleaned: list[str] = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("every item must be a string")
            text = item.strip()
            if text:
                if len(text) > 800:
                    raise ValueError("each item must be at most 800 characters")
                cleaned.append(text)
        if len(cleaned) > 20:
            raise ValueError("at most 20 items are allowed")
        return cleaned


class ManualResponseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=100)
    platform: str = Field(default="Manual", max_length=80)
    content: str = Field(min_length=1, max_length=30000)

    @field_validator("label", "platform")
    @classmethod
    def clean_short_fields(cls, value: str) -> str:
        return _clean_required(value, "response field")

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        return _clean_required(value, "response content")


class SessionBudgetInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_llm_calls: int | None = Field(default=None, ge=0, le=500)
    max_total_tokens: int | None = Field(default=None, ge=0, le=5_000_000)
    max_estimated_cost_usd: float | None = Field(default=None, ge=0, le=1000)
    max_wall_seconds: float | None = Field(default=None, ge=0, le=7200)


class ProviderTestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1, max_length=40)
    model: str | None = Field(default=None, max_length=160)

    @field_validator("provider", "model")
    @classmethod
    def clean_provider_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("field cannot be blank")
        return cleaned


class CreateSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=3, max_length=8000)
    mode: SessionMode = "demo"
    personalization_mode: PersonalizationMode = "objective_first"
    use_saved_context: bool = False
    budget: SessionBudgetInput | None = None
    max_rounds: int = Field(default=2, ge=0, le=2)
    locale: Locale = "zh"
    demo_case_id: str | None = Field(default=None, max_length=80)
    provider: str | None = Field(default=None, max_length=40)
    model: str | None = Field(default=None, max_length=160)
    manual_responses: list[ManualResponseInput] | None = Field(default=None, max_length=8)
    title: str | None = Field(default=None, max_length=120)
    base_session_id: str | None = Field(default=None, max_length=80)

    @field_validator("question")
    @classmethod
    def clean_question(cls, value: str) -> str:
        cleaned = _clean_required(value, "question")
        if len(cleaned) < 3:
            raise ValueError("question must contain at least 3 characters after trimming")
        if len(cleaned) > 8000:
            raise ValueError("question must be at most 8000 characters")
        return cleaned

    @field_validator("demo_case_id", "provider", "model", "title", "base_session_id")
    @classmethod
    def clean_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ExpertPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=100)
    role: str | None = Field(default=None, max_length=120)
    expertise: list[str] | None = Field(default=None, max_length=12)
    objectives: list[str] | None = Field(default=None, max_length=12)
    assigned_provider: str | None = Field(default=None, max_length=40)
    assigned_model: str | None = Field(default=None, max_length=160)

    @field_validator("name", "role", "assigned_provider", "assigned_model")
    @classmethod
    def clean_patch_strings(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("field cannot be blank")
        return cleaned

    @field_validator("expertise", "objectives")
    @classmethod
    def clean_patch_lists(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                continue
            if len(text) > 400:
                raise ValueError("each expert detail must be at most 400 characters")
            cleaned.append(text)
        if len(cleaned) > 12:
            raise ValueError("at most 12 expert details are allowed")
        return cleaned


class PatchSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=120)
    experts: list[ExpertPatch] | None = Field(default=None, max_length=20)
    delete_expert_ids: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required(value, "title")

    @field_validator("delete_expert_ids")
    @classmethod
    def clean_delete_ids(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip()[:100] for item in value if item and item.strip()]
        unique = list(dict.fromkeys(cleaned))
        if len(unique) > 20:
            raise ValueError("at most 20 expert ids may be deleted")
        return unique


class ExpertInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    role: str = Field(min_length=1, max_length=140)
    expertise: list[str] = Field(default_factory=list, max_length=12)
    objectives: list[str] = Field(default_factory=list, max_length=12)
    assigned_provider: str | None = None
    assigned_model: str | None = None

    @field_validator("name", "role")
    @classmethod
    def clean_names(cls, value: str) -> str:
        return _clean_required(value, "expert field")

    @field_validator("expertise", "objectives")
    @classmethod
    def clean_expert_lists(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                continue
            if len(text) > 400:
                raise ValueError("each expert detail must be at most 400 characters")
            cleaned.append(text)
        if len(cleaned) > 12:
            raise ValueError("at most 12 expert details are allowed")
        return cleaned

    @field_validator("assigned_provider", "assigned_model")
    @classmethod
    def clean_assignment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ManualRating(BaseModel):
    model_config = ConfigDict(extra="forbid")

    coverage: int = Field(ge=1, le=5)
    accuracy: int = Field(ge=1, le=5)
    evidence: int = Field(ge=1, le=5)
    diversity: int = Field(ge=1, le=5)
    notes: str = Field(default="", max_length=2000)


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal[
        "what_missing",
        "challenge_consensus",
        "ask_expert",
        "remove_bias",
        "follow_up",
        "reopen",
        "manual_rating",
    ]
    expert: ExpertInput | None = None
    prompt: str | None = Field(default=None, max_length=6000)
    target_expert_id: str | None = Field(default=None, max_length=100)
    locale: Locale | None = None
    model_id: str | None = Field(default=None, max_length=120)
    rating: ManualRating | None = None

    @field_validator("prompt", "target_expert_id", "model_id")
    @classmethod
    def clean_opt(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ManualCompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    responses: list[ManualResponseInput] = Field(min_length=1, max_length=8)
    criteria: list[str] = Field(default_factory=list, max_length=12)
    locale: Locale = "en"

    @field_validator("criteria")
    @classmethod
    def clean_criteria(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                continue
            if len(text) > 240:
                raise ValueError("each criterion must be at most 240 characters")
            cleaned.append(text)
        if len(cleaned) > 12:
            raise ValueError("at most 12 criteria are allowed")
        return cleaned

