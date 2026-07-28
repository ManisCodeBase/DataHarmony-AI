"""Conversation summarization node — collapses old messages after CONVERSATION_SUMMARIZE_THRESHOLD turns.

Prevents context window overflow for very long conversations.
Populated/called in Wave 1 (T105).

Constitution principle: all LLM summary calls are async.
"""

import logging
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from graph.constants import CONVERSATION_SUMMARIZE_THRESHOLD
from graph.state import GraphState

logger = logging.getLogger(__name__)

_SUMMARIZE_PROMPT = """You are a conversation summarizer. The following is a long conversation history.
Produce a concise summary (max 400 words) that captures:
1. The user's main goals and questions
2. Key data findings returned by the system
3. Any write operations that were approved/rejected
4. The current state of the conversation

The summary will replace the older messages to keep the context window manageable.
Respond with only the summary text — no markdown headers, no preamble."""


def _count_human_turns(messages: list) -> int:
    return sum(1 for m in messages if isinstance(m, HumanMessage))


async def maybe_summarize(state: GraphState, llm: BaseChatModel) -> dict[str, Any]:
    """If the conversation exceeds CONVERSATION_SUMMARIZE_THRESHOLD turns, collapse old messages.

    Keeps the last 5 messages verbatim and prepends an AI summary message.
    Returns a state update dict (empty dict if no summarization was needed).
    """
    messages = state.get("messages", [])
    turn_count = _count_human_turns(messages)

    if turn_count < CONVERSATION_SUMMARIZE_THRESHOLD:
        return {}

    logger.info(
        "Thread %s has %d human turns — summarizing old messages",
        state.get("thread_id", "unknown"),
        turn_count,
    )

    # Build a text representation of older messages (everything except last 5)
    older = messages[:-5]
    recent = messages[-5:]

    conversation_text = "\n".join(
        f"[{type(m).__name__}]: {getattr(m, 'content', str(m))[:500]}"
        for m in older
    )

    try:
        summary_response = await llm.ainvoke(
            [
                SystemMessage(content=_SUMMARIZE_PROMPT),
                HumanMessage(content=conversation_text),
            ]
        )
        summary_content = getattr(summary_response, "content", str(summary_response))
    except Exception as exc:  # noqa: BLE001
        logger.warning("Summarization failed: %s — keeping full history", exc)
        return {}

    summary_msg = AIMessage(
        content=f"[Conversation Summary — earlier turns collapsed]\n\n{summary_content}"
    )
    return {"messages": [summary_msg] + recent}
