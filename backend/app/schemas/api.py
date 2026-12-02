"""Request/response models for the REST API."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import Out, Priority
from app.schemas.artifacts import PlanningInput

# -------------------------------------------------------------- auth / users


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshIn(BaseModel):
    refresh_token: str


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    organization: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=1000)


class UserOut(Out):
    id: str
    name: str
    email: str
    role: str
    is_active: bool = True
    organization: str = ""
    bio: str = ""
    created_at: datetime | None = None
    last_login_at: datetime | None = None


class TokenOut(BaseModel):
    user: UserOut
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class ForgotOut(BaseModel):
    message: str
    reset_token: str | None = None


# -------------------------------------------------------------- projects

ProjectStatus = Literal["draft", "in_progress", "completed", "archived"]


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    idea: str = Field(min_length=1, max_length=6000)
    description: str = Field(default="", max_length=6000)
    project_type: str = Field(default="Web application", max_length=100)
    domain: str = Field(default="", max_length=100)
    target_users: str = Field(default="", max_length=500)
    status: ProjectStatus = "draft"


class ProjectUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    idea: str | None = Field(default=None, min_length=1, max_length=6000)
    description: str | None = Field(default=None, max_length=6000)
    project_type: str | None = Field(default=None, max_length=100)
    domain: str | None = Field(default=None, max_length=100)
    target_users: str | None = Field(default=None, max_length=500)
    status: ProjectStatus | None = None


class ProjectOut(Out):
    id: str
    name: str
    idea: str
    description: str = ""
    project_type: str = ""
    domain: str = ""
    target_users: str = ""
    status: str = "draft"
    created_at: datetime
    updated_at: datetime
    progress: int = 0


# -------------------------------------------------------------- chat


class ConversationIn(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=120)


class ConversationOut(Out):
    id: str
    project_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageOut(Out):
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime
    meta: dict[str, Any] = {}


class DecisionIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    source_message_id: str | None = None


class DecisionOut(Out):
    id: str
    project_id: str
    text: str
    source_message_id: str | None = None
    created_at: datetime


# -------------------------------------------------------------- requirements


class RequirementCreateIn(BaseModel):
    kind: Literal["functional", "non_functional"]
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=3000)
    actor: str = Field(default="User", max_length=100)
    priority: Priority = "Medium"
    category: str = Field(default="General", max_length=100)
    acceptance_criteria: list[str] = []
    depends_on: list[str] = []


class RequirementUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=3000)
    actor: str | None = Field(default=None, max_length=100)
    priority: Priority | None = None
    category: str | None = Field(default=None, max_length=100)
    acceptance_criteria: list[str] | None = None
    depends_on: list[str] | None = None
    status: Literal["draft", "approved", "rejected"] | None = None


class RequirementOut(Out):
    id: str
    project_id: str
    req_id: str
    kind: str
    title: str
    description: str = ""
    actor: str = ""
    priority: str = "Medium"
    category: str = ""
    acceptance_criteria: list[str] = []
    depends_on: list[str] = []
    status: str = "draft"
    source: str = "ai"
    created_at: datetime
    updated_at: datetime


class RequirementsOut(BaseModel):
    analysis: dict[str, Any] | None = None
    functional: list[RequirementOut] = []
    non_functional: list[RequirementOut] = []
    stale: bool = False


class BulkStatusIn(BaseModel):
    status: Literal["draft", "approved", "rejected"]
    ids: list[str] | None = None  # None = all (draft only when approving all)


class RefineIn(BaseModel):
    instruction: str = Field(min_length=1, max_length=1000)


class RequirementChangeOut(Out):
    id: str
    project_id: str
    req_id: str
    action: str
    summary: str = ""
    before: dict[str, Any] | None = None
    after: dict[str, Any] | None = None
    created_at: datetime


class ClarificationOut(Out):
    id: str
    project_id: str
    question: str
    reason: str = ""
    suggested_answers: list[str] = []
    answer: str = ""
    status: str = "open"
    created_at: datetime
    answered_at: datetime | None = None


class ClarificationAnswerIn(BaseModel):
    answer: str = Field(default="", max_length=2000)
    status: Literal["open", "answered", "skipped"] | None = None


# -------------------------------------------------------------- artifacts / jobs / versions / documents


class ArtifactOut(BaseModel):
    type: str
    data: dict[str, Any] | None = None
    version: int = 0
    stale: bool = False
    updated_at: datetime | None = None


class ArtifactPutIn(BaseModel):
    data: dict[str, Any]
    note: str = Field(default="Edited manually", max_length=200)


class GenerateIn(BaseModel):
    overwrite_approved: bool = False
    use_clarifications: bool = True
    planning_input: PlanningInput | None = None


class JobOut(Out):
    id: str
    project_id: str
    task: str
    status: str
    progress: int = 0
    message: str = ""
    error: str | None = None
    metrics: dict[str, Any] = {}
    created_at: datetime
    finished_at: datetime | None = None


class VersionMetaOut(Out):
    id: str
    project_id: str
    type: str
    version: int
    source: str = "ai"
    note: str = ""
    created_at: datetime


class VersionOut(VersionMetaOut):
    data: Any = None


class DocumentIn(BaseModel):
    doc_type: Literal["srs", "architecture", "database", "api", "behavior", "tests"]


class DocumentMetaOut(Out):
    id: str
    project_id: str
    doc_type: str
    title: str
    created_at: datetime


class DocumentOut(DocumentMetaOut):
    markdown: str


# -------------------------------------------------------------- support / admin


class TicketIn(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    category: Literal["bug", "question", "feature", "account", "other"] = "question"


class TicketMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class TicketUpdateIn(BaseModel):
    status: Literal["open", "in_progress", "resolved", "closed"]


class TicketMessageOut(BaseModel):
    id: str
    author_id: str
    author_name: str
    is_staff: bool = False
    content: str
    created_at: datetime


class TicketOut(Out):
    id: str
    user_id: str
    user_name: str = ""
    subject: str
    description: str
    category: str
    status: str
    messages: list[TicketMessageOut] = []
    created_at: datetime
    updated_at: datetime


class AdminUserUpdateIn(BaseModel):
    role: Literal["user", "admin"] | None = None
    is_active: bool | None = None


class SettingsIn(BaseModel):
    registration_enabled: bool = True
    max_projects_per_user: int = Field(default=50, ge=1, le=1000)
    ai_max_new_tokens_json: int = Field(default=1600, ge=256, le=4096)
    ai_temperature_json: float = Field(default=0.2, ge=0.0, le=1.0)
    ai_max_new_tokens_chat: int = Field(default=512, ge=64, le=2048)
    ai_temperature_chat: float = Field(default=0.7, ge=0.0, le=1.5)
