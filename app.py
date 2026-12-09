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
    location = st.text_input("Farm location", os.getenv("DEFAULT_LOCATION", "Singapore"))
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

tab_scan, tab_batch, tab_care, tab_weather, tab_sensors = st.tabs(
    ["📷 Scan plant", "📁 Batch scan", "📋 Care routines", "⛅ Weather", "📡 Soil & water sensors"])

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

# ---------- Batch scan ----------
with tab_batch:
    st.subheader("Scan many photos at once")
    st.caption("Upload a batch of plant photos. Each one is identified and checked for "
               "health, then summarized in a table you can download.")

    IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]
    mode = st.radio("Add photos by", ["Folder", "Individual files"], horizontal=True,
                    key="batch_mode")
    if mode == "Folder":
        picked = st.file_uploader(
            "Choose a folder of plant photos", type=IMAGE_TYPES,
            accept_multiple_files="directory", key="batch_folder",
            help="Select one folder. Every photo inside it is included.")
    else:
        picked = st.file_uploader(
            "Upload plant photos", type=IMAGE_TYPES,
            accept_multiple_files=True, key="batch_photos")

    # Folders can contain other files (notes, thumbnails, etc.), so keep images only.
    photos = [p for p in (picked or []) if p.name.lower().endswith(tuple("." + t for t in IMAGE_TYPES))]
    skipped = len(picked or []) - len(photos)

    if photos:
        st.write(f"{len(photos)} photo(s) ready."
                 + (f" Skipped {skipped} non-image file(s)." if skipped else ""))
    elif picked:
        st.warning("No photos (jpg, png, webp) found in that selection.")

    HEALTH_ICON = {"healthy": "🟢", "stressed": "🟡", "sick": "🔴", "unclear": "⚪"}

    if photos and st.button("Analyze all photos", type="primary",
                            disabled=not HAS_AI, help=None if HAS_AI else NO_KEY_HELP):
        rows = []
        details = []
        progress = st.progress(0.0, text="Starting...")
        for idx, photo in enumerate(photos, start=1):
            progress.progress(idx / len(photos), text=f"Analyzing {idx}/{len(photos)}: {photo.name}")
            try:
                data, res = ai.analyze_plant(photo.getvalue(), crop)
                if not data.get("plant_found", True):
                    rows.append({
                        "Photo": photo.name, "Plant": "—", "Health": "⚪ No plant found",
                        "Severity": "—", "Confidence %": data.get("diagnosis_confidence", 0),
                        "Problems": "; ".join(data.get("problems", [])) or "—",
                    })
                else:
                    status = data.get("health_status", "unclear")
                    rows.append({
                        "Photo": photo.name,
                        "Plant": data.get("common_name", "?"),
                        "Health": f"{HEALTH_ICON.get(status, '⚪')} {status.capitalize()}",
                        "Severity": data.get("severity", "?"),
                        "Confidence %": data.get("diagnosis_confidence", 0),
                        "Problems": "; ".join(data.get("problems", [])) or "—",
                    })
                details.append((photo, data, res))
            except ai.AIUnavailable as exc:
                rows.append({"Photo": photo.name, "Plant": "—", "Health": "⚠️ AI unavailable",
                             "Severity": "—", "Confidence %": 0, "Problems": str(exc)})
            except Exception as exc:
                rows.append({"Photo": photo.name, "Plant": "—", "Health": "⚠️ Could not read answer",
                             "Severity": "—", "Confidence %": 0,
                             "Problems": f"{type(exc).__name__}: {exc}"})
        progress.empty()
        st.session_state.batch = {"rows": rows, "details": details}

    if "batch" in st.session_state:
        rows = st.session_state.batch["rows"]
        details = st.session_state.batch["details"]

        # Headline counts
        healthy = sum(1 for r in rows if r["Health"].endswith("Healthy"))
        attention = sum(1 for r in rows if r["Health"].endswith(("Stressed", "Sick")))
        other = len(rows) - healthy - attention
        m1, m2, m3 = st.columns(3)
        m1.metric("🟢 Healthy", healthy)
        m2.metric("🟡 Needs attention", attention)
        m3.metric("⚪ Unclear / errors", other)

        summary = pd.DataFrame(rows)
        st.dataframe(
            summary, hide_index=True, use_container_width=True,
            column_config={
                "Confidence %": st.column_config.ProgressColumn(
                    "Confidence %", format="%d%%", min_value=0, max_value=100),
            },
        )
        st.download_button(
            "⬇️ Download report (CSV)",
            summary.to_csv(index=False).encode("utf-8"),
            file_name="plant_health_report.csv", mime="text/csv")

        with st.expander("See per-photo details"):
            for photo, data, res in details:
                st.markdown(f"**{photo.name}**")
                dc1, dc2 = st.columns([1, 2])
                dc1.image(photo, use_container_width=True)
                with dc2:
                    if not data.get("plant_found", True):
                        st.warning("No clear plant found. " + "; ".join(data.get("problems", [])))
                    else:
                        status = data.get("health_status", "unclear")
                        st.write(f"**{data.get('common_name', '?')}** "
                                 f"({data.get('scientific_name', '')})")
                        st.write(f"Health: {HEALTH_ICON.get(status, '⚪')} {status.capitalize()} · "
                                 f"severity {data.get('severity', '?')} · "
                                 f"confidence {data.get('diagnosis_confidence', '?')}%")
                        if data.get("problems"):
                            st.markdown("Problems: " + "; ".join(data["problems"]))
                        if data.get("immediate_actions"):
                            st.markdown("Suggested actions: " + "; ".join(data["immediate_actions"]))
                    show_provider(res)
                st.divider()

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
