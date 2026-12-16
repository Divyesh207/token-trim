"""Typed inputs and outputs of the cost engine.

Inputs are validated here (ranges, enums); cross-checks that need the catalogue
(unknown model, context window) happen in the optimizer.
"""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TaskType(StrEnum):
    CHAT = "chat"
    CLASSIFICATION = "classification"
    SUMMARIZATION = "summarization"
    CODE_GENERATION = "code_generation"
    RAG_QA = "rag_qa"
    AGENTIC = "agentic"


class QualityRequirement(StrEnum):
    FRONTIER = "frontier"  # "must stay frontier"
    GOOD_ENOUGH = "good_enough"  # "good enough is fine"
    CHEAPEST = "cheapest"  # "cheapest that works"


#: Highest (numerically largest) tier each requirement accepts. Tier 1 is best.
MAX_TIER: dict[QualityRequirement, int] = {
    QualityRequirement.FRONTIER: 1,
    QualityRequirement.GOOD_ENOUGH: 2,
    QualityRequirement.CHEAPEST: 3,
}

TASK_LABELS: dict[TaskType, str] = {
    TaskType.CHAT: "chat",
    TaskType.CLASSIFICATION: "classification/extraction",
    TaskType.SUMMARIZATION: "summarisation",
    TaskType.CODE_GENERATION: "code generation",
    TaskType.RAG_QA: "RAG/Q&A",
    TaskType.AGENTIC: "agentic/multi-step",
}

REQUIREMENT_LABELS: dict[QualityRequirement, str] = {
    QualityRequirement.FRONTIER: "must stay frontier",
    QualityRequirement.GOOD_ENOUGH: "good enough is fine",
    QualityRequirement.CHEAPEST: "cheapest that works",
}


#: Upper bounds on one workload line, shared with the AI intake's cleaning step.
MAX_REQUESTS_PER_MONTH = 10_000_000_000
MAX_INPUT_TOKENS = 2_000_000
MAX_OUTPUT_TOKENS = 1_000_000


class WorkloadLine(BaseModel):
    """One line of a workload, e.g. 'support bot on model X'."""

    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(default=None, max_length=80)
    model_id: str = Field(min_length=1, max_length=80)
    requests_per_month: int = Field(ge=1, le=MAX_REQUESTS_PER_MONTH)
    avg_input_tokens: int = Field(ge=1, le=MAX_INPUT_TOKENS)
    avg_output_tokens: int = Field(ge=1, le=MAX_OUTPUT_TOKENS)
    task_type: TaskType
    quality: QualityRequirement
    cached_prefix_share: float = Field(ge=0.0, le=1.0, description="Share of input that is a repeated prefix")
    batchable_share: float = Field(ge=0.0, le=1.0, description="Share of requests that can wait 24h")
    routing_share: float | None = Field(
        default=None, ge=0.0, le=0.9, description="Override the assumed share of easy requests"
    )


class Workload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lines: list[WorkloadLine] = Field(min_length=1, max_length=20)


Action = Literal["keep", "switch", "route"]
Verdict = Literal["meterline", "savings", "efficient"]


class LeverSavings(BaseModel):
    """Monthly USD saved by each lever, applied in this order. Sums exactly to the total."""

    downgrade: float = 0.0
    routing: float = 0.0
    caching: float = 0.0
    batch: float = 0.0

    def total(self) -> float:
        return self.downgrade + self.routing + self.caching + self.batch


class ModelOption(BaseModel):
    model_id: str
    model_name: str
    provider: str
    tier: int
    monthly_cost: float = Field(
        description="Optimised cost if all traffic moved here (caching + batch applied)"
    )
    list_monthly_cost: float = Field(description="Cost at list price, no caching or batch")
    same_provider: bool
    tradeoff: str


class RoutingAlternative(BaseModel):
    """Keep the current model and route easy requests: shown when another plan won."""

    routed_model_id: str
    routed_model_name: str
    routing_share: float
    monthly_cost: float = Field(description="After caching and batch, before Meterline")
    monthly_savings: float


class LineResult(BaseModel):
    index: int
    label: str | None
    model_id: str
    model_name: str
    task_type: TaskType
    quality: QualityRequirement
    current_monthly: float = Field(
        description="List price plus any automatic caching the provider applies by default"
    )
    action: Action
    target_model_id: str
    target_model_name: str
    routed_model_id: str | None = None
    routed_model_name: str | None = None
    routing_share: float = 0.0
    levers: LeverSavings
    optimized_monthly: float = Field(
        description="After downgrade/routing, caching and batch; before Meterline"
    )
    commitment_savings: float = Field(
        description="Meterline committed-capacity discount on the optimised spend"
    )
    optimized_with_commitment: float
    reason: str
    options: list[ModelOption]
    routing_alternative: RoutingAlternative | None = None
    assumptions: list[str]
    warnings: list[str]


class WorkloadTotals(BaseModel):
    current_monthly: float
    optimized_monthly: float
    commitment_savings: float
    optimized_with_commitment: float
    monthly_savings: float = Field(description="Self-serve savings, excluding Meterline")
    monthly_savings_with_commitment: float
    annual_savings: float
    annual_savings_with_commitment: float
    levers: LeverSavings


class WorkloadReport(BaseModel):
    pricing_version: str
    tiers_version: str
    lines: list[LineResult]
    totals: WorkloadTotals
    verdict: Verdict
    lever_order: list[str]
    assumptions: list[str]
