"""Farm Assistant: run with `streamlit run app.py`.

The app only RECOMMENDS. The farmer decides and carries out every action.
"""
import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import ai_client as ai
import sensors
import weather

load_dotenv()

st.set_page_config(page_title="Farm Assistant", page_icon="🌱", layout="wide")

DISCLAIMER = ("AI suggestions only. You decide what to do. "
              "Confirm serious problems with a local agronomist.")

HAS_GROQ = bool(os.getenv("GROQ_API_KEY"))
HAS_GEMINI = bool(os.getenv("GEMINI_API_KEY"))
HAS_AI = HAS_GROQ or HAS_GEMINI
NO_KEY_HELP = "Add a Groq or Gemini key to your .env file to enable AI features."


def show_provider(res: ai.AIResult) -> None:
    st.caption(f"Answered by: {res.provider.capitalize()}" + (f" ({res.notes})" if res.notes else ""))


def ai_error(exc: Exception) -> None:
    st.error("The AI could not answer. Check your API keys in .env and your internet connection.")
    st.caption(str(exc))


# ---------- Sidebar ----------
with st.sidebar:
    st.title("🌱 Farm Assistant")
    location = st.text_input("Farm location", os.getenv("DEFAULT_LOCATION", "Nairobi"))
    crop = st.text_input("Main crop (optional)", "")
    st.divider()
    st.write("AI keys loaded:")
    st.write(f"Groq: {'✅' if HAS_GROQ else '❌'}  "
             f"Gemini: {'✅' if HAS_GEMINI else '❌'}")
    if not HAS_AI:
        st.warning("No AI key found. " + NO_KEY_HELP)
    st.info(DISCLAIMER)

if "sim" not in st.session_state:
    st.session_state.sim = sensors.SensorSimulator()
sim: sensors.SensorSimulator = st.session_state.sim

tab_scan, tab_care, tab_weather, tab_sensors = st.tabs(
    ["📷 Scan plant", "📋 Care routines", "⛅ Weather", "📡 Soil & water sensors"])

# ---------- Scan plant ----------
with tab_scan:
    st.subheader("Identify a plant and check its health")
    source = st.radio("Photo source", ["Take photo", "Upload photo"], horizontal=True)
    photo = st.camera_input("Take a clear photo of the leaves") if source == "Take photo" \
        else st.file_uploader("Upload a plant photo", type=["jpg", "jpeg", "png", "webp"])

    if photo and st.button("Analyze plant", type="primary", disabled=not HAS_AI, help=None if HAS_AI else NO_KEY_HELP):
        with st.spinner("Analyzing..."):
            try:
                data, res = ai.analyze_plant(photo.getvalue(), crop)
                st.session_state.scan = (data, res)
            except ai.AIUnavailable as exc:
                ai_error(exc)
            except Exception as exc:
                st.error("Could not read the AI's answer. Try again with a clearer photo.")
                st.caption(f"{type(exc).__name__}: {exc}")

    if "scan" in st.session_state:
        data, res = st.session_state.scan
        if not data.get("plant_found", True):
            st.warning("No clear plant found. " + "; ".join(data.get("problems", [])))
        else:
            c1, c2 = st.columns(2)
            c1.metric("Plant", data.get("common_name", "?"),
                      help=data.get("scientific_name", ""))
            c1.caption(f"{data.get('scientific_name', '')} · "
                       f"confidence {data.get('identification_confidence', '?')}%")
            status = data.get("health_status", "unclear")
            icon = {"healthy": "🟢", "stressed": "🟡", "sick": "🔴"}.get(status, "⚪")
            c2.metric("Health", f"{icon} {status.capitalize()}")
            c2.caption(f"Severity: {data.get('severity', '?')} · "
                       f"confidence {data.get('diagnosis_confidence', '?')}%")

            if data.get("needs_additional_care"):
                st.warning("This plant likely needs extra care.")
            if data.get("problems"):
                st.markdown("**Possible problems**")
                for p in data["problems"]:
                    st.markdown(f"- {p}")
            if data.get("immediate_actions"):
                st.markdown("**Suggested actions (your decision)**")
                for a in data["immediate_actions"]:
                    st.markdown(f"- {a}")
            with st.expander("Care routine for this species", expanded=True):
                for k, v in (data.get("care_routine") or {}).items():
                    st.markdown(f"**{k.replace('_', ' ').capitalize()}:** {v}")
            if data.get("when_to_get_expert_help"):
                st.info("When to get expert help: " + data["when_to_get_expert_help"])
            if (data.get("diagnosis_confidence") or 0) < 60:
                st.warning("Low confidence. Take another photo or ask an expert.")
        show_provider(res)

# ---------- Care routines ----------
with tab_care:
    st.subheader("Care routine by plant species")
    species = st.text_input("Plant species", value=crop, placeholder="e.g. tomato, maize, coffee")
    if st.button("Get care routine", disabled=not HAS_AI, help=None if HAS_AI else NO_KEY_HELP) and species.strip():
        with st.spinner("Preparing..."):
            try:
                res = ai.care_routine_for(species.strip(), location)
                st.markdown(res.text)
                show_provider(res)
            except ai.AIUnavailable as exc:
                ai_error(exc)

# ---------- Weather ----------
with tab_weather:
    st.subheader(f"Weather warnings: {location}")
    try:
        geo = weather.geocode(location)
        data = weather.get_forecast(geo["lat"], geo["lon"])
        rows = weather.daily_rows(data)
        warnings = weather.find_warnings(rows)
        cur = data["current"]
        a, b, c = st.columns(3)
        a.metric("Now", f"{cur['temperature_2m']} °C")
        b.metric("Humidity", f"{cur['relative_humidity_2m']} %")
        c.metric("Wind", f"{cur['wind_speed_10m']} km/h")

        if warnings:
            for w in warnings:
                st.error("⚠️ " + w)
        else:
            st.success("No weather warnings in the 7-day forecast.")

        df = pd.DataFrame(rows).rename(columns={
            "date": "Date",
            "conditions": "Conditions",
            "min_c": "Low",
            "max_c": "High",
            "rain_mm": "Rain",
            "rain_chance_%": "Rain chance",
            "wind_kmh": "Wind",
        })
        st.dataframe(
            df, hide_index=True, use_container_width=True,
            column_config={
                "Date": st.column_config.TextColumn("Date"),
                "Low": st.column_config.NumberColumn("Low", format="%.0f °C"),
                "High": st.column_config.NumberColumn("High", format="%.0f °C"),
                "Rain": st.column_config.NumberColumn("Rain", format="%.1f mm"),
                "Rain chance": st.column_config.ProgressColumn(
                    "Rain chance", format="%d%%", min_value=0, max_value=100),
                "Wind": st.column_config.NumberColumn("Wind", format="%.0f km/h"),
            },
        )
        st.caption(f"Forecast data: Open-Meteo for {geo['name']}.")

        if st.button("Get weather advice", disabled=not HAS_AI, help=None if HAS_AI else NO_KEY_HELP):
            with st.spinner("Thinking..."):
                try:
                    res = ai.weather_advice(crop, geo["name"], warnings, weather.summarize(rows))
                    st.markdown(res.text)
                    show_provider(res)
                except ai.AIUnavailable as exc:
                    ai_error(exc)
    except Exception as exc:
        st.error("Could not load weather. Check the location name and your internet connection.")
        st.caption(f"{type(exc).__name__}: {exc}")

# ---------- Sensors ----------
with tab_sensors:
    st.subheader("Soil and water sensors")
    st.caption("Simulated data. No real sensors are connected yet.")
    if st.button("Take new readings"):
        sim.step()

    latest = sim.latest()
    out_of_range = []
    for zone, row in latest.iterrows():
        st.markdown(f"#### {zone}")
        cols = st.columns(4)
        for i, (m, (label, unit, low, high, _)) in enumerate(sensors.METRICS.items()):
            v = row[m]
            s = sensors.status_of(m, v)
            icon = {"ok": "🟢", "low": "🔻", "high": "🔺"}[s]
            # Show how far the reading sits outside its target band, colored red.
            if s == "low":
                delta, delta_color = f"{v - low:.2f} {unit} below target", "inverse"
            elif s == "high":
                delta, delta_color = f"{v - high:+.2f} {unit} above target", "normal"
            else:
                delta, delta_color = None, "off"
            cols[i % 4].metric(f"{icon} {label}", f"{v:.2f} {unit}",
                               delta=delta, delta_color=delta_color,
                               help=f"Target {low}-{high} {unit}")
            if s != "ok":
                out_of_range.append(f"{zone}: {label} is {s} ({v:.2f}{unit}, target {low}-{high})")

    if out_of_range:
        st.warning("Out of range:\n\n" + "\n".join(f"- {x}" for x in out_of_range))
    else:
        st.success("All readings are in range.")

    st.markdown("#### History (last 48 hours)")
    hist = sim.history
    metric = st.selectbox("Metric", list(sensors.METRICS), format_func=lambda m: sensors.METRICS[m][0])
    chart = hist.pivot_table(index="time", columns="zone", values=metric)
    st.line_chart(chart)

    if st.button("Get sensor advice", disabled=not HAS_AI, help=None if HAS_AI else NO_KEY_HELP):
        with st.spinner("Thinking..."):
            try:
                res = ai.sensor_advice(crop, sim.summary_for_ai())
                st.markdown(res.text)
                show_provider(res)
            except ai.AIUnavailable as exc:
                ai_error(exc)

# ---------- Footer ----------
st.divider()
st.caption(DISCLAIMER)
