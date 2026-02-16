"""
Memory Compressor — Uses the LLM to compress conversation history
into a short summary to keep context window small.
"""

import structlog

from backend.models.ollama_client import ollama_client
from backend.agent.prompts import COMPRESSION_PROMPT

logger = structlog.get_logger(__name__)


async def compress_conversation(conversation: list[dict[str, str]]) -> str:
    """
    Compress a conversation history into a summary using the LLM.
    Returns a concise text summary (max ~200 words).
    """
    # Format conversation for the prompt
    conv_text = "\n".join(
        f"{msg['role'].upper()}: {msg['content'][:300]}"
        for msg in conversation
    )

    prompt = COMPRESSION_PROMPT.format(conversation=conv_text)

    try:
        result = await ollama_client.generate(
            prompt=prompt,
            system_prompt="You are a conversation summarizer. Respond only in JSON.",
            format_json=True,
        )

        summary = result.get("summary", "")
        if not summary:
            # Fallback: create a basic summary
            summary = _basic_summary(conversation)

        logger.info("conversation_compressed", summary_length=len(summary))
        return summary

    except Exception as e:
        logger.error("compression_failed", error=str(e))
        return _basic_summary(conversation)


def _basic_summary(conversation: list[dict[str, str]]) -> str:
    """Fallback: create a basic summary without LLM."""
    user_messages = [
        msg["content"][:100]
        for msg in conversation
        if msg["role"] == "user"
    ]

    if not user_messages:
        return "No conversation history."

    topics = "; ".join(user_messages[-5:])
    return f"User discussed: {topics}"
