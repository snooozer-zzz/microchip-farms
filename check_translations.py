"""Check that every piece of interface text exists in all languages.

Run:  python check_translations.py
"""
import re
import string
import sys
from pathlib import Path

import i18n
import sensors
import weather

APP = Path(__file__).with_name("app.py").read_text(encoding="utf-8")

# Keys built at runtime, e.g. t("method_" + m)
DYNAMIC = {
    "src_": ["camera", "upload"],
    "batch_": ["folder", "files"],
    "method_": ["manual", "photo"],
    "ref_": ["ruler", "object", "none"],
    "sev_": ["none", "mild", "moderate", "severe"],
    "status_": ["low", "high"],
    "health_": ["healthy", "stressed", "sick", "unclear"],
    "warn_": list(weather.WARNING_TEXT_EN),
    "metric_": list(sensors.METRICS),
    "db_reason_": ["brackets", "direct", "format", "password", "user", "host", "timeout",
                   "driver", "other"],
    "care_": ["watering", "sunlight", "soil_and_fertilizer", "pruning",
              "pest_and_disease_watch", "harvest_or_seasonal_notes"],
}


def fields(text: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f}


problems = []
used = set(re.findall(r"\bt\(\s*[\"']([a-z0-9_]+)[\"']", APP))
used |= {p + s for p, vals in DYNAMIC.items() for s in vals}
for key in sorted(used):
    if key.endswith("_") and key in DYNAMIC:
        continue
    if not i18n.has(key):
        problems.append(f"missing key: {key}")

for key, entry in i18n.STRINGS.items():
    if len(entry) != len(i18n.LANGUAGES):
        problems.append(f"{key}: has {len(entry)} languages, expected {len(i18n.LANGUAGES)}")
        continue
    base = fields(entry[0])
    for lang, text in zip(i18n.LANGUAGES, entry):
        if not text.strip():
            problems.append(f"{key} [{lang}]: empty")
        elif fields(text) != base:
            problems.append(f"{key} [{lang}]: placeholders {fields(text)} != {base}")

for desc in weather.WMO.values():
    if desc not in i18n.WEATHER:
        problems.append(f"weather condition not translated: {desc}")

unused = sorted(set(i18n.STRINGS) - used)
if unused:
    print("Unused keys (safe to remove):", ", ".join(unused))
if problems:
    print("\n".join(problems))
    sys.exit(1)
print(f"OK: {len(used)} keys used, all present in {len(i18n.LANGUAGES)} languages.")
