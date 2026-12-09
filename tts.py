"""Read text aloud using Google Text-to-Speech (gTTS). Needs internet."""
import io
import re

# App language code -> gTTS language code
GTTS_CODES = {"en": "en", "zh": "zh-CN", "ms": "ms", "ta": "ta"}


def clean_for_speech(text: str) -> str:
    """Remove Markdown symbols and emojis so they are not read out."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)      # [label](link) -> label
    text = re.sub(r"[*_`#>|]+", " ", text)                     # bold, headings, tables
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.MULTILINE)  # bullet markers
    text = re.sub(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]", "", text)  # emojis
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n{2,}", "\n", text).strip()


def speak(text: str, lang: str = "en") -> bytes:
    """Return MP3 audio of the text in the given app language."""
    from gtts import gTTS  # imported here so the rest of the app works without it

    cleaned = clean_for_speech(text)
    if not cleaned:
        raise ValueError("Nothing to read")
    buf = io.BytesIO()
    gTTS(cleaned, lang=GTTS_CODES.get(lang, "en")).write_to_fp(buf)
    return buf.getvalue()
