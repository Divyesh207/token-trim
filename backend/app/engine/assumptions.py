"""Every tunable assumption of the engine, in one place, so it can be cited and reviewed."""

from app.engine.types import TaskType

#: Meterline committed-capacity discount, set by the assignment brief ("assume a flat 20%").
COMMITMENT_DISCOUNT = 0.20

#: Results-page thresholds from the brief (USD per month).
METERLINE_THRESHOLD_USD = 1_000.0
EFFICIENT_THRESHOLD_USD = 50.0

#: Assumed share of requests easy enough for a small model, per task type. Used only by
#: the routing lever, and only when the line stays on its current model. These are
#: judgment calls, deliberately conservative, and overridable per line (routing_share).
ROUTING_SHARE: dict[TaskType, float] = {
    TaskType.CLASSIFICATION: 0.50,  # many labels are unambiguous; small models are rated for this
    TaskType.SUMMARIZATION: 0.30,  # short, single-document summaries
    TaskType.CHAT: 0.30,  # greetings, FAQ-style turns, simple lookups
    TaskType.RAG_QA: 0.25,  # answers that sit verbatim in the retrieved passage
    TaskType.CODE_GENERATION: 0.15,  # boilerplate and small edits only
    TaskType.AGENTIC: 0.10,  # errors compound across steps, so route very little
}

ROUTING_SHARE_REASON = (
    "routing shares are conservative judgment calls by task type (50% classification, 30% "
    "summarisation and chat, 25% RAG, 15% code, 10% agentic): simple, well-specified requests "
    "suit a small model, while multi-step and generative work compounds errors; a router "
    "should be validated on your own traffic before trusting these numbers"
)
