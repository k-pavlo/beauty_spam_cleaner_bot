"""
Gemini API client for spam detection.
"""
import json
import logging
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# Configure Gemini once at import time
genai.configure(api_key=GEMINI_API_KEY)

_model = genai.GenerativeModel(
    model_name=GEMINI_MODEL,
    system_instruction=SYSTEM_PROMPT,
    generation_config=genai.types.GenerationConfig(
        response_mime_type="application/json",
        temperature=0.1,  # Low temperature for consistent classification
    ),
)


async def classify_message(text: str) -> dict:
    """
    Send a message to Gemini and get a spam classification.

    Returns:
        dict with keys:
            - is_spam (bool)
            - reason (str)
        On any error, returns {"is_spam": False, "reason": "classification error"}.
    """
    try:
        response = await _model.generate_content_async(
            f"Classify this message:\n\n{text}"
        )
        raw = response.text.strip()
        result = json.loads(raw)

        # Validate expected keys
        is_spam = bool(result.get("is_spam", False))
        reason = str(result.get("reason", ""))
        return {"is_spam": is_spam, "reason": reason}

    except json.JSONDecodeError:
        logger.warning("Gemini returned non-JSON response: %s", response.text)
        return {"is_spam": False, "reason": "parse error — skipped"}

    except Exception as exc:
        logger.error("Gemini API error: %s", exc)
        return {"is_spam": False, "reason": f"api error: {exc}"}
