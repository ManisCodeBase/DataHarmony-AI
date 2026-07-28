"""Deterministic caps and limits for the true-agentic graph.

All values are enforced by Python code — NEVER delegated to the LLM.
Source of truth for constitution §1.1 'Deterministic Caps' principle.
"""

# Plan-and-execute (Wave 3)
MAX_PLAN_STEPS: int = 10          # hard cap on steps per Plan
MAX_REPLANS_PER_TURN: int = 2     # max times observer may trigger a replan
MAX_RETRIES_PER_STEP: int = 2     # max retries on a single failed step

# Supervisor / workers (Wave 5)
MAX_HANDOFFS_PER_TURN: int = 8    # max supervisor→worker dispatches per user turn

# Human-in-the-loop approval (Wave 2)
APPROVAL_TIMEOUT_MIN: int = 15    # minutes before auto-reject fires

# Cross-system synthesis (Wave 4)
SYNTHESIS_TIMEOUT_S: int = 30     # asyncio.wait_for timeout for synthesis node

# Conversation memory (Wave 1)
TURN_TIMEOUT_S: int = 180         # max seconds for a complete graph turn
CHECKPOINT_TTL_DAYS: int = 30     # days before checkpoints are purged by cleanup
CONVERSATION_SUMMARIZE_THRESHOLD: int = 20  # turns before summarization kicks in
