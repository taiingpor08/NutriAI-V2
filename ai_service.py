# ============================================================
# ai_service.py — Gemini AI Service for NutriAI
# ============================================================
# All Gemini API interaction is handled here, keeping routes clean.
# If you need to swap to a different AI provider, only edit this file.
# ============================================================

from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL

# System prompt that gives the AI its nutrition assistant persona
SYSTEM_PROMPT = (
    "You are NutriAI, a knowledgeable and friendly nutrition assistant. "
    "You help users with calorie tracking, meal planning, macro calculations, "
    "and general nutrition advice. Keep responses concise, practical, and encouraging. "
    "Always recommend consulting a healthcare provider for medical concerns."
)

# ---------------------------------------------------------------
# _is_configured()
# Returns True if the user has replaced the placeholder API key.
# ---------------------------------------------------------------
def _is_configured() -> bool:
    return bool(GEMINI_API_KEY) and GEMINI_API_KEY != "YOUR_GEMINI_API_KEY"


# ---------------------------------------------------------------
# get_nutrition_reply(message, chat_history)
# Sends `message` to Gemini and returns the AI's text reply.
#
# chat_history: list of {"message": str, "reply": str} dicts
#               used to provide conversational context.
# ---------------------------------------------------------------


# ---------------------------------------------------------------
# FOOD SCANNING PROMPT
# Instructs Gemini Vision to return structured JSON nutrition data.
# ---------------------------------------------------------------
SCAN_PROMPT = """You are a nutrition analysis AI. Analyse the food in this image and return a JSON object.

Rules:
- Identify every distinct food item visible.
- Estimate realistic portion sizes based on visual cues (plate size, utensils, hand if visible).
- Return ONLY raw JSON — no markdown, no backticks, no explanation.

JSON schema (return exactly this shape):
{
  "foods": [
    {
      "name": "string — common food name",
      "portion": "string — estimated portion e.g. '150g' or '1 cup'",
      "calories": integer,
      "protein": integer (grams),
      "carbs": integer (grams),
      "fat": integer (grams)
    }
  ],
  "total": {
    "calories": integer,
    "protein": integer,
    "carbs": integer,
    "fat": integer
  },
  "confidence": "high | medium | low",
  "notes": "string — any caveats about the estimate (optional, can be empty string)"
}

If you cannot identify any food in the image, return:
{"error": "No food detected in this image."}
"""


# ---------------------------------------------------------------
# scan_food_image(image_bytes, mime_type)
# Sends an image to Gemini Vision and returns structured
# nutrition data as a dict.
#
# Returns either:
#   {"foods": [...], "total": {...}, "confidence": "...", "notes": "..."}
#   {"error": "reason string"}
# ---------------------------------------------------------------
def scan_food_image(image_bytes: bytes, mime_type: str) -> dict:
    if not _is_configured():
        return {"error": "Gemini API key has not been configured."}

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime_type)
        text_part  = types.Part.from_text(text=SCAN_PROMPT)

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[types.Content(role="user", parts=[image_part, text_part])],
        )

        raw = response.text.strip()

        # Strip markdown fences if Gemini adds them despite instructions
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        import json
        data = json.loads(raw)
        return data

    except Exception as exc:
        return {"error": f"Food analysis failed: {exc}"}


def get_nutrition_reply(message: str, chat_history: list) -> str:
    # Guard: return a friendly error if no API key is configured
    if not _is_configured():
        # ACTION REQUIRED: Set GEMINI_API_KEY in config.py
        return "Gemini API key has not been configured."

    try:
        # Initialise the Gemini client with the API key from config.py
        client = genai.Client(api_key=GEMINI_API_KEY)  # <-- key sourced from config.py

        # Build conversation history for multi-turn context
        history = []
        for turn in chat_history:
            history.append(types.Content(role="user",  parts=[types.Part(text=turn["message"])]))
            history.append(types.Content(role="model", parts=[types.Part(text=turn["reply"])]))

        # Append the new user message
        history.append(types.Content(role="user", parts=[types.Part(text=message)]))

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=history,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
        )
        return response.text

    except Exception as exc:
        # Surface a readable error without crashing the app
        return f"Sorry, I couldn't reach the AI service right now. ({exc})"
