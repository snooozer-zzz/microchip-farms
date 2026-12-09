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


def _groq(prompt: str, image: tuple[str, str] | None, system: str = SYSTEM_RULES) -> str:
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
                {"role": "system", "content": system},
                {"role": "user", "content": content},
            ],
            "temperature": 0.2,
        },
        timeout=(5, float(_cfg("GROQ_TIMEOUT", "15"))),
    )
    _check(resp, "Groq")
    return resp.json()["choices"][0]["message"]["content"]


def _gemini(prompt: str, image: tuple[str, str] | None, system: str = SYSTEM_RULES) -> str:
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
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.2},
        },
        timeout=(5, float(_cfg("GEMINI_TIMEOUT", "45"))),
    )
    _check(resp, "Gemini")
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def ask_ai(prompt: str, image: tuple[str, str] | None = None,
           language: str = "English") -> AIResult:
    """Try Groq; if it errors or times out, try Gemini."""
    system = SYSTEM_RULES
    if language and language != "English":
        rule = f"Write ALL text meant for the farmer in {language}, never in English."
        system += " " + rule
        prompt = f"{rule}\n\n{prompt}\n\nReminder: {rule}"
    errors = []
    for name, fn in (("groq", _groq), ("gemini", _gemini)):
        try:
            text = fn(prompt, image, system)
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
  "fun_fact": "one short, interesting fact about this plant",
  "companion_plants": [{"name": "", "benefit": "why it grows well next to this plant"}],
  "avoid_planting_with": ["plants that should not be grown next to it"],
  "when_to_get_expert_help": ""
}
Use the plant species in the care routine. Give 3-5 companion plants. If the photo is unclear or not a plant, set plant_found false and explain in "problems"."""

JSON_LANGUAGE_RULE = (
    "\nKeep the JSON keys and the fixed values (true/false, health_status, severity) in "
    "English. Write every other text value in {language}. Give scientific_name in Latin."
)


WEATHER_RULE = """
Upcoming weather at the farm:
{weather}
Take this weather into account in "immediate_actions", and add a field
"weather_advice": ["what to do for THIS plant because of the upcoming weather, naming the day"].
Consider rain (watering, drainage, fungal disease, spraying), heat and sun (shade, extra water),
wind (staking, shelter) and cold. If the weather poses no risk to this plant, give one item saying so."""


def analyze_plant(image_bytes: bytes, crop_hint: str = "", language: str = "English",
                  weather_context: str = "") -> tuple[dict, AIResult]:
    prompt = PLANT_PROMPT
    if crop_hint:
        prompt += f"\nThe farmer says this may be: {crop_hint}. Verify; do not just trust it."
    if weather_context:
        prompt += WEATHER_RULE.format(weather=weather_context)
    if language != "English":
        prompt += JSON_LANGUAGE_RULE.format(language=language)
    result = ask_ai(prompt, prepare_image(image_bytes), language)
    return parse_json(result.text), result


def care_routine_for(species: str, region: str = "", language: str = "English") -> AIResult:
    return ask_ai(
        f"Give a practical care routine for {species}"
        + (f" grown near {region}" if region else "")
        + ". Sections: Watering, Sunlight, Soil & fertilizer, Pruning, Common pests/diseases, "
        "Seasonal tasks, Fun fact (one short interesting fact about the plant), "
        "Companion plants (3-5 plants that grow well with it, and why), "
        "Plants to avoid growing nearby. Use short bullet points. "
        "These are recommendations for the farmer.",
        language=language,
    )


HEIGHT_REFERENCES = {
    "ruler": "A ruler or measuring stick with centimetre marks stands next to the plant. "
             "Read the height from its marks.",
    "object": "An object {size} cm tall stands next to the plant. Use it for scale.",
    "none": "There is no reference object. Use clues such as leaf size, pot size or nearby "
            "objects. The estimate will be rough, so keep confidence at 40 or lower.",
}

HEIGHT_PROMPT = """Estimate the height of the main plant in this photo, from the soil surface to its highest point.
{reference}
{species}
Respond with ONLY a JSON object:
{{"plant_visible": true/false, "height_cm": number or null, "confidence": 0-100,
  "method": "one or two sentences on how you estimated the height"}}"""


def estimate_height(image_bytes: bytes, species: str = "", reference: str = "none",
                    reference_size_cm: float | None = None,
                    language: str = "English") -> tuple[dict, AIResult]:
    prompt = HEIGHT_PROMPT.format(
        reference=HEIGHT_REFERENCES[reference].format(size=reference_size_cm),
        species=f"The plant is: {species}." if species else "",
    )
    if language != "English":
        prompt += (f"\nKeep JSON keys and true/false in English. Write \"method\" in {language}.")
    result = ask_ai(prompt, prepare_image(image_bytes), language)
    data = parse_json(result.text)
    try:
        data["height_cm"] = float(data["height_cm"]) if data.get("height_cm") is not None else None
    except (TypeError, ValueError):
        data["height_cm"] = None
    return data, result


def growth_assessment(species: str, location: str, records: list[dict],
                      language: str = "English") -> AIResult:
    lines = "\n".join(
        f"{r['measured_on']}: {r['height_cm']:.1f} cm ({'estimated from photo' if r['method'] == 'photo' else 'measured by hand'})"
        for r in records)
    return ask_ai(
        f"Plant: {species or 'unknown species'}. Farm location: {location or 'unknown'}.\n"
        f"Height records:\n{lines}\n\n"
        "Compare this growth with what is typical for this species at this stage. Say whether "
        "growth looks normal, slow or fast, give likely reasons, and recommend what the farmer "
        "could check or do. Note that photo estimates are approximate. Short bullet points.",
        language=language,
    )


def weather_advice(crop: str, location: str, warnings: list[str], forecast_summary: str,
                   language: str = "English") -> AIResult:
    return ask_ai(
        f"Farm location: {location}. Crop: {crop or 'mixed crops'}.\n"
        f"Weather warnings detected: {warnings or 'none'}.\n"
        f"Forecast:\n{forecast_summary}\n\n"
        "Recommend what the farmer should consider doing over the next 7 days "
        "(protection, irrigation, spraying, harvest timing). Bullet points, most urgent first.",
        language=language,
    )


def sensor_advice(crop: str, readings_summary: str, language: str = "English") -> AIResult:
    return ask_ai(
        f"Crop: {crop or 'mixed crops'}.\n"
        f"Latest soil and water sensor readings (with status vs. target range):\n{readings_summary}\n\n"
        "Recommend what the farmer should do about any out-of-range values "
        "(fertilizer type, irrigation changes, water treatment). Suggest amounts only as rough "
        "guidance and tell the farmer to confirm with a soil test or local agronomist. "
        "Bullet points grouped by zone, most urgent first.",
        language=language,
    )


# ---------- Translation (when the AI answered in the wrong language, or the farmer switched) ----------

KEEP_AS_IS = ("plant_found", "health_status", "severity", "needs_additional_care",
              "scientific_name", "identification_confidence", "diagnosis_confidence",
              "plant_visible", "height_cm", "confidence")


def translate_text(text: str, language: str) -> AIResult:
    return ask_ai(
        f"Translate the following text into {language}. Keep the Markdown formatting, "
        f"numbers and units. Reply with ONLY the translation.\n\n---\n{text}",
        language=language,
    )


def translate_result(data: dict, language: str) -> dict:
    """Translate the text values of an AI JSON answer, keeping keys and fixed values."""
    keep = {k: data[k] for k in KEEP_AS_IS if k in data}
    rest = {k: v for k, v in data.items() if k not in keep}
    if not rest:
        return dict(data)
    result = ask_ai(
        f"Translate every text value in this JSON into {language}. Keep the keys, the structure "
        f"and any numbers unchanged. Reply with ONLY the JSON.\n\n"
        + json.dumps(rest, ensure_ascii=False),
        language=language,
    )
    translated = parse_json(result.text)
    return {**data, **{k: translated.get(k, v) for k, v in rest.items()}, **keep}
