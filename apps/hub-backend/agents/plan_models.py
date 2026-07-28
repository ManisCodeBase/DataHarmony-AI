"""Plan-and-Execute data models.

Spec ref: data-model.md §2.1
Task: T301 (Wave 3 — Plan-and-Execute)

Constitution: MAX_PLAN_STEPS enforced deterministically by Pydantic validation
(never delegated to the LLM).
"""

from datetime import datetime, timezone
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from graph.constants import MAX_PLAN_STEPS


class PlanStep(BaseModel):
    """A single step in an execution plan produced by the planner LLM."""

    index: int = Field(..., ge=0, le=MAX_PLAN_STEPS - 1, description="0-based step index")
    tool_name: str = Field(..., description="Exact MCP tool name, e.g. salesforce__list_accounts")
    system: Literal["salesforce", "sap", "workday", "jira", "local"]
    operation: Literal["read", "create", "update", "delete"] = Field(
        ...,
        description="Must match the tool's registry classification.",
    )
    args_template: dict[str, Any] = Field(
        default_factory=dict,
        description="Tool args. String values may use {{$stepN.field}} template syntax.",
    )
    depends_on: list[int] = Field(
        default_factory=list,
        description="Indices of steps that must complete before this step runs.",
    )
    reasoning: str = Field(
        ...,
        max_length=300,
        description="Why this step is necessary.",
    )


class Plan(BaseModel):
    """An ordered execution plan produced by the planner LLM.

    The `model_validator` enforces a DAG constraint deterministically:
      • No forward references in depends_on
      • No self-references
      • No cycles
      • Max MAX_PLAN_STEPS steps
    """

    goal: str = Field(..., max_length=500, description="Plain-English goal for this execution.")
    steps: list[PlanStep] = Field(
        ...,
        min_length=1,
        max_length=MAX_PLAN_STEPS,
    )

    @model_validator(mode="after")
    def _validate_dag(self) -> "Plan":
        indices = {s.index for s in self.steps}

        for step in self.steps:
            for dep in step.depends_on:
                if dep not in indices:
                    raise ValueError(
                        f"Step {step.index} depends on non-existent step {dep}"
                    )
                if dep >= step.index:
                    raise ValueError(
                        f"Step {step.index} has a forward or self-dependency on step {dep}. "
                        f"depends_on must reference only lower indices."
                    )

        # Cycle detection via DFS
        adj: dict[int, list[int]] = {s.index: list(s.depends_on) for s in self.steps}
        visited: set[int] = set()
        in_stack: set[int] = set()

        def _has_cycle(node: int) -> bool:
            visited.add(node)
            in_stack.add(node)
            for neighbour in adj.get(node, []):
                if neighbour not in visited:
                    if _has_cycle(neighbour):
                        return True
                elif neighbour in in_stack:
                    return True
            in_stack.discard(node)
            return False

        for idx in sorted(indices):
            if idx not in visited:
                if _has_cycle(idx):
                    raise ValueError("Plan has a dependency cycle")

        return self

    def step_at(self, index: int) -> PlanStep:
        """Return the step with the given index, raising KeyError if not found."""
        for step in self.steps:
            if step.index == index:
                return step
        raise KeyError(f"No step with index {index} in plan")


class PlanStepResult(BaseModel):
    """Outcome of executing one PlanStep.

    Populated by executor_node; read by observer_node and template_resolver.
    """

    step_index: int
    tool_name: str
    resolved_args: dict[str, Any] = Field(default_factory=dict)
    success: bool
    result: Optional[dict[str, Any]] = Field(
        default=None,
        description="Parsed tool output on success.",
    )
    error_message: Optional[str] = None
    duration_ms: float = 0.0
    started_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    ended_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    retry_count: int = Field(
        default=0,
        description="How many times this step has been retried by the observer.",
    )
    skipped: bool = Field(
        default=False,
        description="True when the observer skipped a repeatedly-failing step.",
    )
