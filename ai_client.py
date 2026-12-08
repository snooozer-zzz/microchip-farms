"""AI access: Groq first, Gemini as backup (on error or slow response)."""
import base64
import io
import json
import os
import re
from dataclasses import dataclass

import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

SYSTEM_RULES = (
    "You are an agricultural advisor assisting a farmer. You only RECOMMEND; "
    "the farmer decides and performs every action. Never claim to have done "
    "anything. Be practical and concise. If you are unsure, say so and lower "
    "your confidence."
)


def _check(resp: requests.Response, provider: str) -> None:
    """Raise an error that includes the provider's explanation."""
    if not resp.ok:
        raise RuntimeError(f"{provider} HTTP {resp.status_code}: {resp.text[:300]}")


class AIUnavailable(Exception):
    """Raised when both Groq and Gemini fail."""


@dataclass
class AIResult:
    text: str
    provider: str
    notes: str = ""


def _cfg(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def prepare_image(data: bytes, max_side: int = 1024) -> tuple[str, str]:
    """Resize and re-encode as JPEG. Returns (base64, mime_type)."""
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode(), "image/jpeg"


def _groq(prompt: str, image: tuple[str, str] | None) -> str:
    key = _cfg("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY not set")
    if image:
        model = _cfg("GROQ_VISION_MODEL")
        if not model:
            raise RuntimeError("GROQ_VISION_MODEL not set in .env (run check_models.py)")
    else:
        model = _cfg("GROQ_TEXT_MODEL", "openai/gpt-oss-120b")
    content: list[dict] = [{"type": "text", "text": prompt}]
    if image:
        b64, mime = image
        content.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})
    resp = requests.post(
        GROQ_URL,
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_RULES},
                {"role": "user", "content": content},
            ],
            "temperature": 0.2,
        },
        timeout=(5, float(_cfg("GROQ_TIMEOUT", "15"))),
    )
    _check(resp, "Groq")
    return resp.json()["choices"][0]["message"]["content"]


def _gemini(prompt: str, image: tuple[str, str] | None) -> str:
    key = _cfg("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    parts: list[dict] = [{"text": prompt}]
    if image:
        b64, mime = image
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})
    resp = requests.post(
        GEMINI_URL.format(model=_cfg("GEMINI_MODEL", "gemini-flash-latest")),
        headers={"x-goog-api-key": key},
        json={
            "systemInstruction": {"parts": [{"text": SYSTEM_RULES}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.2},
        },
        timeout=(5, float(_cfg("GEMINI_TIMEOUT", "45"))),
    )
    _check(resp, "Gemini")
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def ask_ai(prompt: str, image: tuple[str, str] | None = None) -> AIResult:
    """Try Groq; if it errors or times out, try Gemini."""
    errors = []
    for name, fn in (("groq", _groq), ("gemini", _gemini)):
        try:
            text = fn(prompt, image)
            notes = f"Groq failed ({errors[0]}), used Gemini." if errors else ""
            return AIResult(text=text, provider=name, notes=notes)
        except Exception as exc:  # network, timeout, HTTP error, bad payload
            errors.append(f"{name}: {exc}")
    raise AIUnavailable(" | ".join(errors))


def parse_json(text: str) -> dict:
    """Extract the first JSON object from a model reply."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in AI reply")
    return json.loads(text[start : end + 1])


# ---------- Feature prompts ----------

PLANT_PROMPT = """Look at this plant photo and respond with ONLY a JSON object:
{
  "plant_found": true/false,
  "common_name": "",
  "scientific_name": "",
  "identification_confidence": 0-100,
  "health_status": "healthy" | "stressed" | "sick" | "unclear",
  "problems": ["suspected disease, pest or deficiency, with the visible sign"],
  "severity": "none" | "mild" | "moderate" | "severe",
  "needs_additional_care": true/false,
  "diagnosis_confidence": 0-100,
  "immediate_actions": ["what the farmer should do now"],
  "care_routine": {
    "watering": "", "sunlight": "", "soil_and_fertilizer": "",
    "pruning": "", "pest_and_disease_watch": "", "harvest_or_seasonal_notes": ""
  },
  "when_to_get_expert_help": ""
}
Use the plant species in the care routine. If the photo is unclear or not a plant, set plant_found false and explain in "problems"."""


def analyze_plant(image_bytes: bytes, crop_hint: str = "") -> tuple[dict, AIResult]:
    prompt = PLANT_PROMPT
    if crop_hint:
        prompt += f"\nThe farmer says this may be: {crop_hint}. Verify; do not just trust it."
    result = ask_ai(prompt, prepare_image(image_bytes))
    return parse_json(result.text), result


def care_routine_for(species: str, region: str = "") -> AIResult:
    return ask_ai(
        f"Give a practical care routine for {species}"
        + (f" grown near {region}" if region else "")
        + ". Sections: Watering, Sunlight, Soil & fertilizer, Pruning, Common pests/diseases, "
        "Seasonal tasks. Use short bullet points. These are recommendations for the farmer."
    )


def weather_advice(crop: str, location: str, warnings: list[str], forecast_summary: str) -> AIResult:
    return ask_ai(
        f"Farm location: {location}. Crop: {crop or 'mixed crops'}.\n"
        f"Weather warnings detected: {warnings or 'none'}.\n"
        f"Forecast:\n{forecast_summary}\n\n"
        "Recommend what the farmer should consider doing over the next 7 days "
        "(protection, irrigation, spraying, harvest timing). Bullet points, most urgent first."
    )


def sensor_advice(crop: str, readings_summary: str) -> AIResult:
    return ask_ai(
        f"Crop: {crop or 'mixed crops'}.\n"
        f"Latest soil and water sensor readings (with status vs. target range):\n{readings_summary}\n\n"
        "Recommend what the farmer should do about any out-of-range values "
        "(fertilizer type, irrigation changes, water treatment). Suggest amounts only as rough "
        "guidance and tell the farmer to confirm with a soil test or local agronomist. "
        "Bullet points grouped by zone, most urgent first."
    )
