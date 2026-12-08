# Farm Assistant

A Python app for farmers. It identifies plants from photos, checks plant health,
suggests care routines, warns about weather, and shows soil/water nutrient levels
(simulated). It only recommends; the farmer decides.

## Run in VS Code

```bash
cd farm_assistant
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then put your keys in .env
streamlit run app.py
```

API keys:
- Groq: https://console.groq.com/keys
- Gemini: https://aistudio.google.com/apikey

## If the AI says "404" or "model not found"

AI providers retire models regularly. Run:

```bash
python check_models.py
```

It lists the models your keys can use and tests the ones set in `.env`.
Copy a working model name into `GROQ_VISION_MODEL`, `GROQ_TEXT_MODEL` or
`GEMINI_MODEL` in `.env`, then restart the app.

## How it works

- `ai_client.py`: tries Groq first (15 s timeout, set `GROQ_TIMEOUT`). On any error or
  timeout it retries with Gemini. The answer shows which one replied.
- `weather.py`: 7-day forecast from Open-Meteo (free, no key) and warning rules for
  frost, heat, heavy rain, strong wind and dry spells. Thresholds are at the top of the file.
- `sensors.py`: simulated sensors for 3 zones (moisture, N, P, K, soil pH, water pH,
  water EC, water nitrate). Some values are out of range on purpose. To use real
  sensors later, replace `SensorSimulator.step`.
- `app.py`: the Streamlit interface.
