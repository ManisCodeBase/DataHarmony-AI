"""Intent classifier using structured LLM output."""

import json
import logging
from typing import Literal
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)

INTENT_CLASSIFICATION_PROMPT = """You are an intent classifier for a multi-system enterprise AI hub.

Analyze the user message and classify it into exactly one of these intents:
- read_report: User wants to retrieve/view/summarize data (e.g. "show me sales data", "list open Jira tickets")
- write_update: User wants to create/update/delete data (e.g. "create a Salesforce account", "update employee record")
- mixed: User wants both read AND write operations (e.g. "create an account and show me the updated list")
- clarification_needed: The message is too ambiguous to determine intent (e.g. "do the thing", "process that")

Respond with a JSON object only:
{"intent": "<one of the 4 values above>", "reasoning": "<brief explanation>"}"""


IntentType = Literal["read_report", "write_update", "mixed", "clarification_needed"]


async def classify_intent(message: str, llm: BaseChatModel) -> IntentType:
    """Classify user message intent using LLM structured output."""
    try:
        messages = [
            SystemMessage(content=INTENT_CLASSIFICATION_PROMPT),
            HumanMessage(content=message),
        ]
        response = await llm.ainvoke(messages)
        content = response.content if hasattr(response, "content") else str(response)

        # Extract JSON from response
        content = content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]

        parsed = json.loads(content)
        intent = parsed.get("intent", "clarification_needed")

        valid_intents = {"read_report", "write_update", "mixed", "clarification_needed"}
        if intent not in valid_intents:
            logger.warning("Invalid intent '%s' from LLM, defaulting to clarification_needed", intent)
            return "clarification_needed"

        logger.info("Intent classified as '%s' for message: %.50s...", intent, message)
        return intent  # type: ignore[return-value]

    except Exception as exc:
        logger.error("Intent classification failed: %s", exc)
        return "clarification_needed"
