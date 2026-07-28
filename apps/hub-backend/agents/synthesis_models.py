"""Cross-system synthesis output models.

Spec ref: data-model.md §2.3
Task: T401 (Wave 4 — Cross-System Synthesis)

These models are the structured output of the synthesis_node LLM call.
The LLM is constrained to produce only these types via
`llm.with_structured_output(SynthesisFindings)`.
"""

from typing import Literal
from pydantic import BaseModel, Field


class Correlation(BaseModel):
    """A meaningful relationship found between two or more enterprise systems."""

    systems: list[str] = Field(
        ...,
        min_length=2,
        description="Names of the enterprise systems involved in this correlation.",
    )
    join_key: str = Field(
        ...,
        description="The shared identifier used to link records across systems, e.g. 'employee_id'.",
    )
    matched_ids: list[str] = Field(
        default_factory=list,
        description="Specific IDs where the correlation was confirmed.",
    )
    finding: str = Field(
        ...,
        max_length=500,
        description="Plain-English description of what this correlation reveals.",
    )


class Anomaly(BaseModel):
    """A value that is outside the expected range or inconsistent with other data."""

    system: str
    entity_id: str = Field(..., description="ID of the entity containing the anomaly.")
    field: str = Field(..., description="Name of the field that is anomalous.")
    value: str = Field(..., description="The observed anomalous value.")
    expected: str = Field(..., description="What was expected or what the normal range is.")
    severity: Literal["low", "medium", "high"]


class RiskFlag(BaseModel):
    """A business risk identified by comparing data across multiple systems."""

    title: str = Field(
        ...,
        max_length=120,
        description="Short title, e.g. '3 opportunities blocked by open P1 bugs'.",
    )
    description: str = Field(
        ...,
        max_length=500,
        description="Detailed description of the risk and its business impact.",
    )
    systems_involved: list[str] = Field(
        ...,
        min_length=1,
        description="Enterprise systems that contributed evidence for this risk.",
    )
    severity: Literal["low", "medium", "high"]


class Recommendation(BaseModel):
    """An actionable suggestion derived from the cross-system analysis."""

    title: str = Field(..., max_length=120)
    action: str = Field(
        ...,
        max_length=500,
        description="Concrete next step the user should take.",
    )
    priority: Literal["low", "medium", "high"]


class SynthesisFindings(BaseModel):
    """Structured output of the cross-system synthesis agent.

    All four lists default to empty so the model can be used even when no
    insights are found.  Check `is_empty` before rendering a PDF section.
    """

    correlations: list[Correlation] = Field(default_factory=list)
    anomalies: list[Anomaly] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        """True when the synthesis found nothing meaningful to report."""
        return not (
            self.correlations or self.anomalies
            or self.risk_flags or self.recommendations
        )

    @property
    def summary_counts(self) -> dict[str, int]:
        """Compact count dict for SSE event payload."""
        return {
            "correlation_count":    len(self.correlations),
            "anomaly_count":        len(self.anomalies),
            "risk_flag_count":      len(self.risk_flags),
            "recommendation_count": len(self.recommendations),
        }
