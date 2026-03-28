from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class Priority(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class Team(str, Enum):
    billing = "billing"
    technical_support = "technical_support"
    security_ops = "security_ops"
    logistics = "logistics"
    customer_success = "customer_success"


class ResolutionCode(str, Enum):
    refund_approved = "refund_approved"
    force_reset_and_escalate = "force_reset_and_escalate"
    replacement_and_shipping_credit = "replacement_and_shipping_credit"


class TicketRecord(BaseModel):
    ticket_id: str
    customer_name: str
    account_tier: str
    subject: str
    message: str
    region: str
    contract_notes: list[str] = Field(default_factory=list)
    account_flags: list[str] = Field(default_factory=list)
    recent_events: list[str] = Field(default_factory=list)


class KnowledgeArticle(BaseModel):
    article_id: str
    title: str
    body: str
    tags: list[str] = Field(default_factory=list)


class TaskDefinition(BaseModel):
    task_id: str
    difficulty: Literal["easy", "medium", "hard"]
    title: str
    description: str
    instruction: str
    ticket: TicketRecord
    knowledge_base: list[KnowledgeArticle]
    max_steps: int = 8
    expected_priority: Priority
    expected_team: Team
    expected_resolution: ResolutionCode
    required_article_ids: list[str] = Field(default_factory=list)
    reply_keyword_groups: list[list[str]] = Field(default_factory=list)


class OpenTicketAction(BaseModel):
    action_type: Literal["open_ticket"]
    ticket_id: str


class SearchPolicyAction(BaseModel):
    action_type: Literal["search_policy"]
    query: str


class SetPriorityAction(BaseModel):
    action_type: Literal["set_priority"]
    priority: Priority


class RouteTicketAction(BaseModel):
    action_type: Literal["route_ticket"]
    team: Team


class SendReplyAction(BaseModel):
    action_type: Literal["send_reply"]
    message: str


class ResolveTicketAction(BaseModel):
    action_type: Literal["resolve_ticket"]
    resolution_code: ResolutionCode


Action = Annotated[
    Union[
        OpenTicketAction,
        SearchPolicyAction,
        SetPriorityAction,
        RouteTicketAction,
        SendReplyAction,
        ResolveTicketAction,
    ],
    Field(discriminator="action_type"),
]


class Observation(BaseModel):
    task_id: str
    instruction: str
    available_ticket_ids: list[str]
    active_ticket: TicketRecord | None = None
    search_results: list[KnowledgeArticle] = Field(default_factory=list)
    recent_actions: list[str] = Field(default_factory=list)
    score_so_far: float = 0.0
    steps_remaining: int


class EpisodeState(BaseModel):
    episode_id: str
    task: TaskDefinition
    opened_ticket_id: str | None = None
    last_search_results: list[KnowledgeArticle] = Field(default_factory=list)
    search_history: list[str] = Field(default_factory=list)
    matched_article_ids: list[str] = Field(default_factory=list)
    priority: Priority | None = None
    routed_team: Team | None = None
    drafted_reply: str | None = None
    resolution_code: ResolutionCode | None = None
    action_log: list[str] = Field(default_factory=list)
    total_reward: float = 0.0
    steps_taken: int = 0
    done: bool = False


class ResetRequest(BaseModel):
    task_id: str | None = None


class ResetResponse(BaseModel):
    episode_id: str
    observation: Observation
    info: dict[str, str]


class StepRequest(BaseModel):
    episode_id: str
    action: Action


class StepResponse(BaseModel):
    observation: Observation
    reward: float
    done: bool
    truncated: bool
    info: dict[str, object]


class StateResponse(BaseModel):
    episode_id: str
    state: EpisodeState


class TaskSummary(BaseModel):
    task_id: str
    difficulty: Literal["easy", "medium", "hard"]
    title: str
    description: str


class GradeRequest(BaseModel):
    episode_id: str


class GradeBreakdown(BaseModel):
    opened_ticket: float
    used_required_knowledge: float
    priority: float
    routing: float
    reply: float
    resolution: float
    total: float


class GradeResponse(BaseModel):
    episode_id: str
    task_id: str
    score: float
    passed: bool
    breakdown: GradeBreakdown
    notes: list[str]


class BaselineTaskScore(BaseModel):
    task_id: str
    score: float
    steps: int


class BaselineResponse(BaseModel):
    average_score: float
    task_scores: list[BaselineTaskScore]

