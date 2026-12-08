"""List the AI models your keys can use, and test the ones set in .env.

Run:  python check_models.py
"""
import io

import requests
from PIL import Image

import ai_client as ai


def list_groq() -> None:
    key = ai._cfg("GROQ_API_KEY")
    print("\n=== Groq models available to your key ===")
    if not key:
        print("GROQ_API_KEY not set")
        return
    r = requests.get("https://api.groq.com/openai/v1/models",
                     headers={"Authorization": f"Bearer {key}"}, timeout=15)
    if not r.ok:
        print(f"HTTP {r.status_code}: {r.text[:300]}")
        return
    for m in sorted(x["id"] for x in r.json().get("data", [])):
        print(" ", m)


def list_gemini() -> None:
    key = ai._cfg("GEMINI_API_KEY")
    print("\n=== Gemini models available to your key ===")
    if not key:
        print("GEMINI_API_KEY not set")
        return
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     headers={"x-goog-api-key": key}, params={"pageSize": 1000}, timeout=15)
    if not r.ok:
        print(f"HTTP {r.status_code}: {r.text[:300]}")
        return
    for m in r.json().get("models", []):
        if "generateContent" in m.get("supportedGenerationMethods", []):
            print(" ", m["name"].removeprefix("models/"))


def test(label: str, fn, image) -> None:
    try:
        reply = fn("Reply with the single word OK.", image)
        print(f"  [WORKS]  {label}: {reply.strip()[:40]!r}")
    except Exception as exc:
        print(f"  [FAILS]  {label}: {exc}")


if __name__ == "__main__":
    list_groq()
    list_gemini()

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (40, 160, 60)).save(buf, format="JPEG")
    photo = ai.prepare_image(buf.getvalue())

    print("\n=== Testing the models set in .env ===")
    print(f"GROQ_TEXT_MODEL={ai._cfg('GROQ_TEXT_MODEL', 'openai/gpt-oss-120b')}")
    test("Groq text", ai._groq, None)
    print(f"GROQ_VISION_MODEL={ai._cfg('GROQ_VISION_MODEL') or '(empty)'}")
    test("Groq photo", ai._groq, photo)
    print(f"GEMINI_MODEL={ai._cfg('GEMINI_MODEL', 'gemini-flash-latest')}")
    test("Gemini text", ai._gemini, None)
    test("Gemini photo", ai._gemini, photo)
