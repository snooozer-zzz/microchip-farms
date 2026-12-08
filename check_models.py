"""Find AI models that work with your keys and (optionally) save them to .env.

Run:  python check_models.py
"""
import io
import os
import re
from pathlib import Path

import requests
from PIL import Image

import ai_client as ai

ENV_FILE = Path(__file__).with_name(".env")
TEST_TIMEOUT = "20"  # seconds per model during the search
MAX_TRIES = 10       # models to try per provider

# Model names containing these words cannot do chat + photos.
SKIP_WORDS = ("whisper", "tts", "guard", "orpheus", "playai", "allam", "compound",
              "embedding", "embed", "-image", "imagen", "veo", "audio",
              "live", "deep-research", "robotics", "computer-use", "aqa", "lyria")


def usable(name: str) -> bool:
    return not any(w in name.lower() for w in SKIP_WORDS)


def groq_models() -> list[str]:
    r = requests.get("https://api.groq.com/openai/v1/models",
                     headers={"Authorization": f"Bearer {ai._cfg('GROQ_API_KEY')}"}, timeout=15)
    r.raise_for_status()
    return sorted(m["id"] for m in r.json().get("data", []) if usable(m["id"]))


def gemini_models() -> list[str]:
    r = requests.get("https://generativelanguage.googleapis.com/v1beta/models",
                     headers={"x-goog-api-key": ai._cfg("GEMINI_API_KEY")},
                     params={"pageSize": 1000}, timeout=15)
    r.raise_for_status()
    names = [m["name"].removeprefix("models/") for m in r.json().get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    names = [n for n in names if usable(n) and "gemma" not in n]

    def speed_rank(n: str) -> tuple:  # try fast, stable models first
        return ("flash-lite" not in n, "flash" not in n, "preview" in n or "exp" in n, n)
    return sorted(names, key=speed_rank)


def find_working(label: str, candidates: list[str], env_var: str, timeout_var: str,
                 fn, photo) -> str | None:
    print(f"\n=== Looking for a {label} model that can read photos ===")
    old_model, old_timeout = os.environ.get(env_var), os.environ.get(timeout_var)
    os.environ[timeout_var] = TEST_TIMEOUT
    found = None
    try:
        for model in candidates[:MAX_TRIES]:
            os.environ[env_var] = model
            try:
                reply = fn("What colour is this image? One word.", photo)
                print(f"  [WORKS]  {model}  -> {reply.strip()[:30]!r}")
                found = model
                break
            except Exception as exc:
                print(f"  [FAILS]  {model}: {str(exc)[:120]}")
    finally:
        for var, val in ((env_var, old_model), (timeout_var, old_timeout)):
            if val is None:
                os.environ.pop(var, None)
            else:
                os.environ[var] = val
    if not found:
        print(f"  No working {label} photo model found.")
    return found


def save_to_env(values: dict[str, str]) -> None:
    text = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    for key, val in values.items():
        line = f"{key}={val}"
        if re.search(rf"^{key}=.*$", text, flags=re.MULTILINE):
            text = re.sub(rf"^{key}=.*$", line, text, flags=re.MULTILINE)
        else:
            text = text.rstrip("\n") + f"\n{line}\n"
    ENV_FILE.write_text(text, encoding="utf-8")
    print(f"Saved to {ENV_FILE}")


if __name__ == "__main__":
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (40, 160, 60)).save(buf, format="JPEG")
    photo = ai.prepare_image(buf.getvalue())

    results: dict[str, str] = {}

    if ai._cfg("GROQ_API_KEY"):
        try:
            g = find_working("Groq", groq_models(), "GROQ_VISION_MODEL", "GROQ_TIMEOUT",
                             ai._groq, photo)
            if g:
                results["GROQ_VISION_MODEL"] = g
        except Exception as exc:
            print(f"Could not list Groq models: {exc}")
    else:
        print("GROQ_API_KEY not set")

    if ai._cfg("GEMINI_API_KEY"):
        try:
            m = find_working("Gemini", gemini_models(), "GEMINI_MODEL", "GEMINI_TIMEOUT",
                             ai._gemini, photo)
            if m:
                results["GEMINI_MODEL"] = m
        except Exception as exc:
            print(f"Could not list Gemini models: {exc}")
    else:
        print("GEMINI_API_KEY not set")

    print("\n=== Result ===")
    if not results:
        print("No working photo models found. Send a screenshot of this output.")
    else:
        for k, v in results.items():
            print(f"  {k}={v}")
        if "GROQ_VISION_MODEL" not in results:
            print("  (Groq has no photo model for you; photos will use Gemini. That is fine.)")
        if input("\nWrite these lines into .env? [y/n]: ").strip().lower() == "y":
            save_to_env(results)
            print("Now restart the app:  streamlit run app.py")
        else:
            print("Not saved. You can copy the lines above into .env yourself.")
