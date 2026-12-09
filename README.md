# Farm Assistant

A Python app for farmers. It identifies plants from photos, checks plant health,
suggests care routines, tracks plant growth, warns about weather, and shows soil/water
nutrient levels (simulated). It only recommends; the farmer decides.

Languages: English, 中文, Bahasa Melayu, தமிழ் (pick one at the top of the sidebar).

## Run in VS Code

First time? Follow the step-by-step guide in [SETUP.md](SETUP.md).

To put the app online for phones (with a password), follow [DEPLOY.md](DEPLOY.md).


```bash
python -m venv .venv
.venv\Scripts\activate           # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Mac/Linux: cp .env.example .env, then put your keys in .env
streamlit run app.py
```

API keys:
- Groq: https://console.groq.com/keys
- Gemini: https://aistudio.google.com/apikey

## Features

- **Scan plant**: take or upload a photo. Shows your photo next to an example photo of
  the species the AI thinks it is, the health check, and a care routine with a fun fact,
  companion plants and plants to avoid nearby. Ask whether the identification was
  correct; answers are saved for review.
- **Read aloud**: the 🔊 button reads the care routine in the selected language.
- **Batch scan**: analyse a folder of photos and download a CSV report.
- **Growth tracker**: record plant height by hand or from a photo (the AI estimates the
  height, best with a ruler in the photo). Shows a chart, growth per week, and an AI
  check of whether growth is normal.
- **Care routines**, **Weather** warnings and **Soil & water sensors** (simulated).

## Where data is saved

Growth records and identification feedback (including photos) are stored in an online
database when `DATABASE_URL` is set (see DEPLOY.md). Otherwise they are stored on your
computer in `data/farm.db`, which is not uploaded to GitHub. Delete it to start fresh.

## If the AI says "404" or "model not found"

AI providers retire models regularly. Run:

```bash
python check_models.py
```

It tries the models your keys can use, finds ones that can read photos,
and offers to save them into `.env`. Then restart the app.

## Files

- `app.py`: the Streamlit interface.
- `ai_client.py`: tries Groq first (15 s timeout, set `GROQ_TIMEOUT`). On any error or
  timeout it retries with Gemini. Every prompt asks for answers in the selected language.
- `i18n.py`: all interface text in the four languages. After changing it, run
  `python check_translations.py` to find missing text.
- `plant_photos.py`: example photos from iNaturalist, with Wikipedia as backup (no key needed).
- `tts.py`: read-aloud using Google Text-to-Speech (gTTS, needs internet).
- `storage.py`: saves growth records and feedback in the online database or in `data/`.
- `weather.py`: 7-day forecast from Open-Meteo (free, no key) and warning rules for
  frost, heat, heavy rain, strong wind and dry spells. Thresholds are at the top of the file.
- `sensors.py`: simulated sensors for 3 zones (moisture, N, P, K, soil pH, water pH,
  water EC, water nitrate). Some values are out of range on purpose. To use real
  sensors later, replace `SensorSimulator.step`.
