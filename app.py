"""Bulb: run with `streamlit run app.py`.

The app only RECOMMENDS. The farmer decides and carries out every action.
"""
import hmac
import os
import time
import uuid
from datetime import date

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import ai_client as ai
import i18n
import plant_photos
import sensors
import storage
import tts
import weather

load_dotenv()

st.set_page_config(page_title="Bulb", page_icon="🌱", layout="wide")

HAS_GROQ = bool(os.getenv("GROQ_API_KEY"))
HAS_GEMINI = bool(os.getenv("GEMINI_API_KEY"))
HAS_AI = HAS_GROQ or HAS_GEMINI

IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]
HEALTH_ICON = {"healthy": "🟢", "stressed": "🟡", "sick": "🔴", "unclear": "⚪"}

LANG = "en"  # replaced by the sidebar language picker below


def t(key: str, **kwargs) -> str:
    return i18n.tr(LANG, key, **kwargs)


def no_key_help() -> str | None:
    return None if HAS_AI else t("no_key_help")


def show_provider(res: ai.AIResult) -> None:
    text = t("answered_by", provider=res.provider.capitalize())
    st.caption(text + (f" ({res.notes})" if res.notes else ""))


def ai_error(exc: Exception) -> None:
    st.error(t("ai_error"))
    st.caption(str(exc))


def bad_answer(exc: Exception) -> None:
    st.error(t("bad_ai_answer"))
    st.caption(f"{type(exc).__name__}: {exc}")


DB_PROBLEM: str | None = None  # reason the database failed during this page load


def db(fn, *args, default=None, **kwargs):
    """Call a storage function. If the database is down, return `default` instead of crashing."""
    global DB_PROBLEM
    try:
        return fn(*args, **kwargs)
    except storage.StorageUnavailable as exc:
        DB_PROBLEM = exc.reason
        return default


def show_db_problem() -> None:
    """Explain a database failure. Call it where the farmer would notice missing data."""
    if DB_PROBLEM:
        st.error("⚠️ " + t("db_error"))
        st.caption(t("db_reason_" + DB_PROBLEM))


def health_label(status: str) -> str:
    key = f"health_{status}"
    return f"{HEALTH_ICON.get(status, '⚪')} {t(key) if i18n.has(key) else status}"


def care_label(key: str) -> str:
    k = "care_" + key
    return t(k) if i18n.has(k) else key.replace("_", " ").capitalize()


def photo_picker(prefix: str, camera_label: str, upload_label: str):
    source = st.radio(t("photo_source"), ["camera", "upload"], horizontal=True,
                      format_func=lambda o: t("src_" + o), key=f"{prefix}_source")
    if source == "camera":
        return st.camera_input(camera_label, key=f"{prefix}_camera")
    return st.file_uploader(upload_label, type=IMAGE_TYPES, key=f"{prefix}_upload")


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def cached_reference_photo(scientific: str, common: str) -> dict | None:
    return plant_photos.reference_photo(scientific, common)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_weather(place: str) -> tuple[dict, dict]:
    geo = weather.geocode(place)
    return geo, weather.get_forecast(geo["lat"], geo["lon"])


def weather_context(place: str) -> tuple[str, str | None]:
    """Forecast summary for AI prompts, and the place name. ("", None) if unavailable."""
    try:
        geo, data = cached_weather(place)
        rows = weather.daily_rows(data)
        warnings = weather.find_warnings(rows)
        return (f"Location: {geo['name']}\n{weather.summarize(rows)}\n"
                f"Warnings: {'; '.join(warnings) or 'none'}", geo["name"])
    except Exception:
        return "", None


def scan_text(data: dict) -> str:
    """All farmer-facing text of a scan result, for the language check."""
    parts = [str(x) for k in ("problems", "immediate_actions", "weather_advice")
             for x in (data.get(k) or [])]
    parts += [str(v) for v in (data.get("care_routine") or {}).values()]
    parts.append(str(data.get("fun_fact", "")))
    return " ".join(parts)


def scan_in_language(scan: dict) -> dict:
    """Scan result in the current language. Translates once per language and keeps it."""
    versions = scan["versions"]
    if LANG not in versions:
        source = versions[scan["lang"]]
        try:
            with st.spinner(t("translating")):
                versions[LANG] = ai.translate_result(source, AI_LANG)
        except Exception:
            st.caption(t("translate_failed"))
            versions[LANG] = source  # do not ask the AI again on every click
    return versions[LANG]


def new_scan(data: dict, res: ai.AIResult, photo: bytes, place: str | None) -> dict:
    if i18n.looks_untranslated(scan_text(data), LANG):
        try:
            with st.spinner(t("translating")):
                data = ai.translate_result(data, AI_LANG)
        except Exception:
            pass  # show what the AI wrote; scan_in_language will not retry for this language
    return {"id": uuid.uuid4().hex, "lang": LANG, "versions": {LANG: data}, "res": res,
            "photo": photo, "place": place}


def new_text(res: ai.AIResult) -> dict:
    """Store an AI text answer by language, fixing it if the AI ignored the language."""
    text = res.text
    if i18n.looks_untranslated(text, LANG):
        try:
            with st.spinner(t("translating")):
                text = ai.translate_text(text, AI_LANG).text
        except Exception:
            pass
    return {"id": uuid.uuid4().hex, "res": res, "lang": LANG, "texts": {LANG: text}}


def text_in_language(store: dict) -> str:
    texts = store["texts"]
    if LANG not in texts:
        try:
            with st.spinner(t("translating")):
                texts[LANG] = ai.translate_text(texts[store["lang"]], AI_LANG).text
        except Exception:
            st.caption(t("translate_failed"))
            texts[LANG] = texts[store["lang"]]  # do not ask the AI again on every click
    return texts[LANG]


@st.cache_data(show_spinner=False, max_entries=50)
def cached_speech(text: str, lang: str) -> bytes:
    return tts.speak(text, lang)


def read_aloud(text: str, key: str) -> None:
    """Button that lets the AI assistant read the text to the farmer."""
    if st.button(t("read_aloud"), key=f"tts_{key}", help=t("read_aloud_help")):
        with st.spinner(t("preparing_audio")):
            try:
                st.audio(cached_speech(text, LANG), format="audio/mp3", autoplay=True)
            except ImportError:
                st.error(t("tts_missing"))
            except Exception as exc:
                st.error(t("tts_error"))
                st.caption(f"{type(exc).__name__}: {exc}")


def companions_list(data: dict) -> list[tuple[str, str]]:
    out = []
    for c in data.get("companion_plants") or []:
        if isinstance(c, dict):
            out.append((str(c.get("name", "")), str(c.get("benefit", ""))))
        elif c:
            out.append((str(c), ""))
    return [(n, b) for n, b in out if n]


def scan_speech_text(data: dict) -> str:
    parts = [t("tts_intro", name=data.get("common_name", ""))]
    for k, v in (data.get("care_routine") or {}).items():
        if v:
            parts.append(f"{care_label(k)}: {v}.")
    if data.get("fun_fact"):
        parts.append(f"{t('fun_fact')}: {data['fun_fact']}")
    comps = companions_list(data)
    if comps:
        parts.append(t("companion_plants") + ": " + "; ".join(
            f"{n}, {b}" if b else n for n, b in comps) + ".")
    if data.get("avoid_planting_with"):
        parts.append(t("avoid_planting") + ": " + ", ".join(map(str, data["avoid_planting_with"])) + ".")
    if data.get("weather_advice"):
        parts.append(" ".join(map(str, data["weather_advice"])))
    parts.append(t("disclaimer"))
    return "\n".join(parts)


# ---------- Password ----------
# Spaces around the password are ignored: phone keyboards often add one after a word.
APP_PASSWORD = os.getenv("APP_PASSWORD", "").strip()


def require_password() -> None:
    """Show a login screen if APP_PASSWORD is set. Without it (local use) the app is open."""
    global LANG
    if not APP_PASSWORD or st.session_state.get("authenticated"):
        return
    LANG = st.selectbox("🌐 Language / 语言 / Bahasa / மொழி", list(i18n.LANGUAGES),
                        format_func=i18n.LANGUAGES.get, key="login_lang")
    st.title("🌱 " + t("app_title"))
    with st.form("login"):
        password = st.text_input(t("password"), type="password")
        if st.form_submit_button(t("log_in"), type="primary"):
            if hmac.compare_digest(password.strip().encode(), APP_PASSWORD.encode()):
                st.session_state.authenticated = True
                st.session_state.lang = LANG  # keep the chosen language after login
                st.rerun()
            time.sleep(1)  # slow down password guessing
            st.error(t("wrong_password"))
    st.stop()


require_password()

# ---------- Sidebar ----------
with st.sidebar:
    LANG = st.selectbox("🌐 Language / 语言 / Bahasa / மொழி", list(i18n.LANGUAGES),
                        format_func=i18n.LANGUAGES.get, key="lang")
    AI_LANG = i18n.AI_LANGUAGE[LANG]
    st.title("🌱 " + t("app_title"))
    location = st.text_input(t("farm_location"), os.getenv("DEFAULT_LOCATION", "Singapore"),
                             key="location")
    crop = st.text_input(t("main_crop"), "", key="crop")
    st.divider()
    st.write(t("keys_loaded"))
    st.write(f"Groq: {'✅' if HAS_GROQ else '❌'}  Gemini: {'✅' if HAS_GEMINI else '❌'}")
    if not HAS_AI:
        st.warning(t("no_key_found") + " " + t("no_key_help"))
    st.info(t("disclaimer"))
    if APP_PASSWORD and not storage.is_online_database():
        st.warning(t("no_online_db"))
    if APP_PASSWORD and st.button(t("log_out")):
        st.session_state.clear()
        st.rerun()

if "sim" not in st.session_state:
    st.session_state.sim = sensors.SensorSimulator()
sim: sensors.SensorSimulator = st.session_state.sim

tab_scan, tab_batch, tab_growth, tab_care, tab_weather, tab_sensors = st.tabs([
    "📷 " + t("tab_scan"), "📁 " + t("tab_batch"), "📏 " + t("tab_growth"),
    "📋 " + t("tab_care"), "⛅ " + t("tab_weather"), "📡 " + t("tab_sensors")])


# ---------- Scan plant ----------
def render_feedback(scan: dict) -> None:
    data, res, sid = scan["versions"][scan["lang"]], scan["res"], scan["id"]
    done: dict = st.session_state.setdefault("fb_done", {})
    st.markdown(f"**{t('fb_question')}**")
    if sid in done:
        answer = done[sid]
        st.success(t("fb_thanks_wrong", name=answer) if answer else t("fb_thanks"))
        return

    def save(correct: bool, answer: str = "") -> None:
        saved = db(storage.save_feedback,
            correct=correct, ai_common_name=data.get("common_name", ""),
            ai_scientific_name=data.get("scientific_name", ""),
            ai_confidence=data.get("identification_confidence"), provider=res.provider,
            farmer_answer=answer, photo_bytes=scan["photo"])
        if saved is None:
            show_db_problem()
            return
        done[sid] = answer
        if answer:
            st.session_state.care_species = answer  # pre-fill the Care routines tab
        st.rerun()

    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button(t("fb_yes"), key=f"fb_yes_{sid}"):
        save(True)
    if c2.button(t("fb_no"), key=f"fb_no_{sid}"):
        st.session_state[f"fb_wrong_{sid}"] = True
    if st.session_state.get(f"fb_wrong_{sid}"):
        with st.form(f"fb_form_{sid}"):
            answer = st.text_input(t("fb_correct_name"), placeholder=t("fb_correct_ph"))
            if st.form_submit_button(t("fb_submit")):
                save(False, answer)


def render_scan(scan: dict) -> None:
    data, res = scan_in_language(scan), scan["res"]
    if not data.get("plant_found", True):
        st.image(scan["photo"], width=300)
        st.warning(t("no_plant_found") + " " + "; ".join(map(str, data.get("problems", []))))
        show_provider(res)
        return

    common = data.get("common_name", "?")
    scientific = data.get("scientific_name", "")

    # Farmer's photo next to an example photo of the identified species
    p1, p2 = st.columns(2)
    with p1:
        st.markdown(f"**{t('your_photo')}**")
        st.image(scan["photo"], use_container_width=True)
    with p2:
        st.markdown(f"**{t('example_photo', name=common)}**")
        with st.spinner(t("finding_example")):
            ref = cached_reference_photo(scientific, common)
        if ref:
            st.image(ref["url"], use_container_width=True)
            st.caption(t("photo_credit", source=ref["source"], credit=ref["credit"])
                       + (f" · [{t('more_info')}]({ref['link']})" if ref.get("link") else ""))
        else:
            st.info(t("no_example_photo"))
    st.caption(t("compare_hint"))

    c1, c2 = st.columns(2)
    c1.metric(t("plant"), common, help=scientific)
    c1.caption(f"*{scientific}* · {t('confidence', value=data.get('identification_confidence', '?'))}")
    c2.metric(t("health"), health_label(data.get("health_status", "unclear")))
    severity = data.get("severity", "?")
    c2.caption(t("severity", value=t("sev_" + severity) if i18n.has("sev_" + severity) else severity)
               + " · " + t("confidence", value=data.get("diagnosis_confidence", "?")))

    render_feedback(scan)
    st.divider()

    if data.get("needs_additional_care"):
        st.warning(t("needs_care"))
    if data.get("problems"):
        st.markdown(f"**{t('problems')}**")
        for p in data["problems"]:
            st.markdown(f"- {p}")
    if data.get("immediate_actions"):
        st.markdown(f"**{t('suggested_actions')}**")
        for a in data["immediate_actions"]:
            st.markdown(f"- {a}")
    if data.get("weather_advice"):
        st.markdown(f"**⛅ {t('weather_aware', place=scan['place'])}**")
        for w in data["weather_advice"]:
            st.markdown(f"- {w}")
    if scan["place"]:
        st.caption(t("weather_checked", place=scan["place"]))
    else:
        st.caption(t("no_weather_for_scan"))

    with st.expander(t("care_routine_species"), expanded=True):
        for k, v in (data.get("care_routine") or {}).items():
            st.markdown(f"**{care_label(k)}:** {v}")
        if data.get("fun_fact"):
            st.info(f"💡 **{t('fun_fact')}:** {data['fun_fact']}")
        comps = companions_list(data)
        if comps:
            st.markdown(f"**🌼 {t('companion_plants')}**")
            for name, benefit in comps:
                st.markdown(f"- **{name}**" + (f": {benefit}" if benefit else ""))
        if data.get("avoid_planting_with"):
            st.markdown(f"**🚫 {t('avoid_planting')}:** "
                        + ", ".join(map(str, data["avoid_planting_with"])))
        read_aloud(scan_speech_text(data), key=f"scan_{scan['id']}_{LANG}")

    if data.get("when_to_get_expert_help"):
        st.info(t("expert_help") + " " + str(data["when_to_get_expert_help"]))
    if (data.get("diagnosis_confidence") or 0) < 60:
        st.warning(t("low_confidence"))
    show_provider(res)


with tab_scan:
    st.subheader(t("scan_title"))
    st.caption("📱 " + t("phone_tip"))
    photo = photo_picker("scan", t("take_photo"), t("upload_photo"))

    if photo and st.button(t("analyze_plant"), type="primary", disabled=not HAS_AI,
                           help=no_key_help()):
        with st.spinner(t("checking_weather")):
            forecast, place = weather_context(location)
        with st.spinner(t("analyzing")):
            try:
                data, res = ai.analyze_plant(photo.getvalue(), crop, AI_LANG, forecast)
                st.session_state.scan = new_scan(data, res, photo.getvalue(), place)
            except ai.AIUnavailable as exc:
                ai_error(exc)
            except Exception as exc:
                bad_answer(exc)

    if "scan" in st.session_state:
        render_scan(st.session_state.scan)

    with st.expander(t("fb_history")):
        correct, total = db(storage.feedback_stats, default=(0, 0))
        show_db_problem()
        if not total:
            st.caption(t("fb_none"))
        else:
            st.metric(t("fb_accuracy"), f"{correct / total:.0%}", help=t("fb_accuracy_help"))
            st.caption(t("fb_counts", correct=correct, total=total))
            st.dataframe(pd.DataFrame([{
                t("col_date"): f["created"][:16].replace("T", " "),
                t("col_ai_said"): f["ai_common_name"],
                t("col_correct"): "✅" if f["correct"] else "❌",
                t("col_farmer_said"): f["farmer_answer"],
            } for f in db(storage.list_feedback, default=[])]), hide_index=True, use_container_width=True)

# ---------- Batch scan ----------
with tab_batch:
    st.subheader(t("batch_title"))
    st.caption(t("batch_caption"))

    mode = st.radio(t("add_photos_by"), ["folder", "files"], horizontal=True,
                    format_func=lambda o: t("batch_" + o), key="batch_mode")
    if mode == "folder":
        picked = st.file_uploader(
            t("choose_folder"), type=IMAGE_TYPES,
            accept_multiple_files="directory", key="batch_folder",
            help=t("choose_folder_help"))
    else:
        picked = st.file_uploader(
            t("upload_photos"), type=IMAGE_TYPES,
            accept_multiple_files=True, key="batch_photos")

    # Folders can contain other files (notes, thumbnails, etc.), so keep images only.
    photos = [p for p in (picked or []) if p.name.lower().endswith(tuple("." + x for x in IMAGE_TYPES))]
    skipped = len(picked or []) - len(photos)

    if photos:
        st.write(t("photos_ready", n=len(photos))
                 + (" " + t("skipped_files", n=skipped) if skipped else ""))
    elif picked:
        st.warning(t("no_photos_found"))

    COL_PHOTO, COL_PLANT, COL_HEALTH = t("col_photo"), t("col_plant"), t("col_health")
    COL_SEV, COL_CONF, COL_PROB = t("col_severity"), t("col_confidence"), t("col_problems")

    if photos and st.button(t("analyze_all"), type="primary",
                            disabled=not HAS_AI, help=no_key_help()):
        rows, statuses, details = [], [], []
        progress = st.progress(0.0, text=t("starting"))
        for idx, photo in enumerate(photos, start=1):
            progress.progress(idx / len(photos),
                              text=t("analyzing_n", i=idx, n=len(photos), name=photo.name))
            try:
                data, res = ai.analyze_plant(photo.getvalue(), crop, AI_LANG)
                if i18n.looks_untranslated(scan_text(data), LANG):
                    try:
                        data = ai.translate_result(data, AI_LANG)
                    except Exception:
                        pass  # keep the AI's original wording
                if not data.get("plant_found", True):
                    status, plant, health = "unclear", "—", "⚪ " + t("no_plant_found")
                else:
                    status = data.get("health_status", "unclear")
                    plant, health = data.get("common_name", "?"), health_label(status)
                rows.append({
                    COL_PHOTO: photo.name, COL_PLANT: plant, COL_HEALTH: health,
                    COL_SEV: data.get("severity", "?") if plant != "—" else "—",
                    COL_CONF: data.get("diagnosis_confidence", 0),
                    COL_PROB: "; ".join(map(str, data.get("problems", []))) or "—",
                })
                statuses.append(status)
                details.append((photo, data, res))
            except ai.AIUnavailable as exc:
                rows.append({COL_PHOTO: photo.name, COL_PLANT: "—", COL_HEALTH: "⚠️ " + t("ai_unavailable"),
                             COL_SEV: "—", COL_CONF: 0, COL_PROB: str(exc)})
                statuses.append("error")
            except Exception as exc:
                rows.append({COL_PHOTO: photo.name, COL_PLANT: "—", COL_HEALTH: "⚠️ " + t("unreadable_answer"),
                             COL_SEV: "—", COL_CONF: 0, COL_PROB: f"{type(exc).__name__}: {exc}"})
                statuses.append("error")
        progress.empty()
        st.session_state.batch = {"rows": rows, "statuses": statuses, "details": details}

    if "batch" in st.session_state:
        batch = st.session_state.batch
        rows, details = batch["rows"], batch["details"]
        statuses = batch.get("statuses", [])

        healthy = statuses.count("healthy")
        attention = statuses.count("stressed") + statuses.count("sick")
        m1, m2, m3 = st.columns(3)
        m1.metric("🟢 " + t("health_healthy"), healthy)
        m2.metric("🟡 " + t("needs_attention"), attention)
        m3.metric("⚪ " + t("unclear_errors"), len(rows) - healthy - attention)

        summary = pd.DataFrame(rows)
        conf_col = summary.columns[4] if len(summary.columns) > 4 else COL_CONF
        st.dataframe(
            summary, hide_index=True, use_container_width=True,
            column_config={conf_col: st.column_config.ProgressColumn(
                conf_col, format="%d%%", min_value=0, max_value=100)},
        )
        st.download_button(
            "⬇️ " + t("download_csv"),
            summary.to_csv(index=False).encode("utf-8-sig"),
            file_name="plant_health_report.csv", mime="text/csv")

        with st.expander(t("per_photo_details")):
            for photo, data, res in details:
                st.markdown(f"**{photo.name}**")
                dc1, dc2 = st.columns([1, 2])
                dc1.image(photo, use_container_width=True)
                with dc2:
                    if not data.get("plant_found", True):
                        st.warning(t("no_plant_found") + " " + "; ".join(map(str, data.get("problems", []))))
                    else:
                        st.write(f"**{data.get('common_name', '?')}** "
                                 f"({data.get('scientific_name', '')})")
                        st.write(f"{t('health')}: {health_label(data.get('health_status', 'unclear'))} · "
                                 + t("confidence", value=data.get("diagnosis_confidence", "?")))
                        if data.get("problems"):
                            st.markdown(f"{t('problems')}: " + "; ".join(map(str, data["problems"])))
                        if data.get("immediate_actions"):
                            st.markdown(f"{t('suggested_actions')}: "
                                        + "; ".join(map(str, data["immediate_actions"])))
                    show_provider(res)
                st.divider()

# ---------- Growth tracker ----------
with tab_growth:
    st.subheader(t("growth_title"))
    st.caption(t("growth_caption_online") if storage.is_online_database() else t("growth_caption"))
    if st.session_state.pop("growth_saved", False):
        st.success("✅ " + t("saved"))

    plants = db(storage.list_plants, default=None)
    db_down = plants is None
    plants = plants or []
    show_db_problem()
    if not db_down:
        with st.expander("➕ " + t("add_plant"), expanded=not plants):
            with st.form("add_plant_form", clear_on_submit=True):
                prev = st.session_state.get("scan")
                last_scan = prev["versions"][prev["lang"]] if prev else {}
                new_name = st.text_input(t("plant_name"), placeholder=t("plant_name_ph"))
                new_species = st.text_input(t("plant_species"),
                                            value=last_scan.get("common_name", "") or crop)
                if st.form_submit_button(t("add_plant_btn")):
                    if not new_name.strip():
                        st.error(t("name_required"))
                    else:
                        try:
                            if db(storage.add_plant, new_name, new_species) is not None:
                                st.rerun()
                            show_db_problem()
                        except ValueError:
                            st.error(t("plant_exists"))

    if db_down:
        pass  # the database error is already shown above
    elif not plants:
        st.info(t("no_plants"))
    else:
        by_id = {p["id"]: p for p in plants}
        pid = st.selectbox(t("choose_plant"), list(by_id), key="growth_plant",
                           format_func=lambda i: f"{by_id[i]['name']} ({by_id[i]['species'] or '?'})")
        plant = by_id[pid]

        # --- Add a measurement ---
        st.markdown(f"#### {t('add_measurement')}")
        method = st.radio(t("how_measure"), ["manual", "photo"], horizontal=True,
                          format_func=lambda m: t("method_" + m), key="growth_method")
        g1, g2 = st.columns(2)
        when = g1.date_input(t("measure_date"), value=date.today(), max_value=date.today(),
                             key="growth_date")
        note = g2.text_input(t("note_optional"), key="growth_note")

        if method == "manual":
            height = st.number_input(t("height_cm"), min_value=0.0, max_value=5000.0, step=0.5,
                                     key="growth_manual_height")
            if st.button(t("save_measurement"), type="primary", key="save_manual"):
                if height <= 0:
                    st.error(t("height_positive"))
                else:
                    if db(storage.add_measurement, pid, when, height, "manual", note=note):
                        st.session_state.growth_saved = True
                        st.rerun()
                    show_db_problem()
        else:
            gphoto = photo_picker("growth", t("take_growth_photo"), t("upload_growth_photo"))
            ref = st.selectbox(t("reference_object"), ["ruler", "object", "none"],
                               format_func=lambda r: t("ref_" + r), key="growth_ref")
            ref_size = (st.number_input(t("ref_size_cm"), min_value=1.0, value=30.0, step=1.0,
                                        key="growth_ref_size") if ref == "object" else None)
            st.caption(t("photo_tip"))

            if gphoto and st.button(t("estimate_height"), disabled=not HAS_AI, help=no_key_help(),
                                    key="estimate_btn"):
                with st.spinner(t("analyzing")):
                    try:
                        est, res = ai.estimate_height(gphoto.getvalue(), plant["species"], ref,
                                                      ref_size, AI_LANG)
                        st.session_state.height_est = {"id": uuid.uuid4().hex, "plant": pid,
                                                       "est": est, "res": res,
                                                       "photo": gphoto.getvalue()}
                    except ai.AIUnavailable as exc:
                        ai_error(exc)
                    except Exception as exc:
                        bad_answer(exc)

            est_state = st.session_state.get("height_est")
            if est_state and est_state["plant"] == pid:
                est = est_state["est"]
                ai_height = est.get("height_cm")
                if ai_height and est.get("plant_visible", True):
                    st.success(t("ai_estimate", h=f"{ai_height:.1f}",
                                 conf=est.get("confidence", "?")))
                else:
                    st.warning(t("no_height_estimate"))
                if est.get("method"):
                    st.caption(str(est["method"]))
                show_provider(est_state["res"])
                final = st.number_input(t("confirm_height"), min_value=0.0, max_value=5000.0,
                                        value=min(float(ai_height or 0.0), 5000.0), step=0.5,
                                        key=f"confirm_height_{est_state['id']}")
                if st.button(t("save_measurement"), type="primary", key="save_photo"):
                    if final <= 0:
                        st.error(t("height_positive"))
                    else:
                        if db(storage.add_measurement, pid, when, final, "photo",
                              photo_bytes=est_state["photo"], note=note,
                              ai_estimate_cm=ai_height):
                            del st.session_state.height_est
                            st.session_state.growth_saved = True
                            st.rerun()
                        show_db_problem()

        # --- History ---
        st.markdown(f"#### {t('growth_history', name=plant['name'])}")
        records = db(storage.list_measurements, pid, default=[])
        if not records:
            st.info(t("no_measurements"))
        else:
            df = pd.DataFrame(records)
            df["measured_on"] = pd.to_datetime(df["measured_on"])
            first, last = df.iloc[0], df.iloc[-1]
            m1, m2, m3 = st.columns(3)
            prev_delta = (f"{last.height_cm - df.iloc[-2].height_cm:+.1f} cm"
                          if len(df) > 1 else None)
            m1.metric(t("latest_height"), f"{last.height_cm:.1f} cm", delta=prev_delta)
            m2.metric(t("total_growth"), f"{last.height_cm - first.height_cm:+.1f} cm")
            days = (last.measured_on - first.measured_on).days
            m3.metric(t("growth_per_week"),
                      f"{(last.height_cm - first.height_cm) / days * 7:.1f} cm" if days > 0 else "—",
                      help=t("growth_per_week_help"))

            chart = df.groupby("measured_on")["height_cm"].last().rename(t("height_cm"))
            st.line_chart(chart, x_label=t("col_date"), y_label=t("height_cm"))

            st.dataframe(pd.DataFrame({
                t("col_date"): df["measured_on"].dt.date,
                t("height_cm"): df["height_cm"],
                t("col_method"): df["method"].map(lambda m: t("method_" + m)),
                t("col_ai_estimate"): df["ai_estimate_cm"],
                t("col_note"): df["note"],
            }), hide_index=True, use_container_width=True)

            with_photos = [r for r in records if r["photo"]]
            if with_photos:
                with st.expander(t("growth_photos", n=len(with_photos))):
                    cols = st.columns(4)
                    for i, r in enumerate(with_photos):
                        cols[i % 4].image(r["photo"], use_container_width=True,
                                          caption=f"{r['measured_on']} · {r['height_cm']:.1f} cm")

            if st.button("🤖 " + t("assess_growth"), disabled=not HAS_AI, help=no_key_help(),
                         key="assess_btn"):
                with st.spinner(t("thinking")):
                    try:
                        res = ai.growth_assessment(plant["species"], location, records, AI_LANG)
                        st.session_state.growth_advice = {**new_text(res), "plant": pid}
                    except ai.AIUnavailable as exc:
                        ai_error(exc)
            advice = st.session_state.get("growth_advice")
            if advice and advice["plant"] == pid:
                st.markdown(text_in_language(advice))
                show_provider(advice["res"])

        with st.expander("🗑️ " + t("manage_records")):
            if records:
                labels = {r["id"]: f"{r['measured_on']} · {r['height_cm']:.1f} cm · "
                                   f"{t('method_' + r['method'])}" for r in records}
                mid = st.selectbox(t("choose_measurement"), list(labels),
                                   format_func=labels.get, key="delete_measurement")
                if st.button(t("delete_measurement"), key="delete_measurement_btn"):
                    db(storage.delete_measurement, mid)
                    st.rerun()
                st.divider()
            sure = st.checkbox(t("confirm_delete_plant", name=plant["name"]),
                               key=f"confirm_delete_{pid}")
            if st.button(t("delete_plant"), disabled=not sure, key="delete_plant_btn"):
                db(storage.delete_plant, pid)
                st.session_state.pop("growth_plant", None)
                st.rerun()

# ---------- Care routines ----------
with tab_care:
    st.subheader(t("care_title"))
    if "care_species" not in st.session_state:
        st.session_state.care_species = crop
    species = st.text_input(t("plant_species"), key="care_species", placeholder=t("species_ph"))
    if st.button(t("get_care"), disabled=not HAS_AI, help=no_key_help()) and species.strip():
        with st.spinner(t("preparing")):
            try:
                res = ai.care_routine_for(species.strip(), location, AI_LANG)
                st.session_state.care = new_text(res)
            except ai.AIUnavailable as exc:
                ai_error(exc)
    if "care" in st.session_state:
        care = st.session_state.care
        care_text = text_in_language(care)
        st.markdown(care_text)
        show_provider(care["res"])
        read_aloud(care_text, key=f"care_{care['id']}_{LANG}")

# ---------- Weather ----------
with tab_weather:
    st.subheader(t("weather_title", place=location))
    try:
        geo, data = cached_weather(location)
        rows = weather.daily_rows(data)
        warning_items = weather.warning_items(rows)
        cur = data["current"]
        a, b, c = st.columns(3)
        a.metric(t("now"), f"{cur['temperature_2m']} °C")
        b.metric(t("humidity"), f"{cur['relative_humidity_2m']} %")
        c.metric(t("wind"), f"{cur['wind_speed_10m']} km/h")

        if warning_items:
            for w in warning_items:
                st.error("⚠️ " + t("warn_" + w["kind"], date=w["date"], value=w["value"]))
        else:
            st.success(t("no_weather_warnings"))

        cols = {"date": t("col_date"), "conditions": t("conditions"), "min_c": t("low"),
                "max_c": t("high"), "rain_mm": t("rain"), "rain_chance_%": t("rain_chance"),
                "wind_kmh": t("wind")}
        df = pd.DataFrame(rows)
        df["conditions"] = df["conditions"].map(lambda x: i18n.weather_condition(LANG, x))
        df = df.rename(columns=cols)
        st.dataframe(
            df, hide_index=True, use_container_width=True,
            column_config={
                cols["date"]: st.column_config.TextColumn(cols["date"]),
                cols["min_c"]: st.column_config.NumberColumn(cols["min_c"], format="%.0f °C"),
                cols["max_c"]: st.column_config.NumberColumn(cols["max_c"], format="%.0f °C"),
                cols["rain_mm"]: st.column_config.NumberColumn(cols["rain_mm"], format="%.1f mm"),
                cols["rain_chance_%"]: st.column_config.ProgressColumn(
                    cols["rain_chance_%"], format="%d%%", min_value=0, max_value=100),
                cols["wind_kmh"]: st.column_config.NumberColumn(cols["wind_kmh"], format="%.0f km/h"),
            },
        )
        st.caption(t("forecast_source", place=geo["name"]))

        if st.button(t("get_weather_advice"), disabled=not HAS_AI, help=no_key_help()):
            with st.spinner(t("thinking")):
                try:
                    res = ai.weather_advice(crop, geo["name"], weather.find_warnings(rows),
                                            weather.summarize(rows), AI_LANG)
                    st.markdown(new_text(res)["texts"][LANG])
                    show_provider(res)
                except ai.AIUnavailable as exc:
                    ai_error(exc)
    except Exception as exc:
        st.error(t("weather_error"))
        st.caption(f"{type(exc).__name__}: {exc}")

# ---------- Sensors ----------
with tab_sensors:
    st.subheader(t("sensors_title"))
    st.caption(t("sensors_caption"))
    if st.button(t("take_readings")):
        sim.step()

    latest = sim.latest()
    out_of_range = []
    for zone, row in latest.iterrows():
        st.markdown(f"#### {zone}")
        cols = st.columns(4)
        for i, (m, (_, unit, low, high, _kind)) in enumerate(sensors.METRICS.items()):
            label = t("metric_" + m)
            v = row[m]
            s = sensors.status_of(m, v)
            icon = {"ok": "🟢", "low": "🔻", "high": "🔺"}[s]
            # Show how far the reading sits outside its target band, colored red.
            if s == "low":
                delta, delta_color = t("below_target", v=f"{v - low:.2f}", unit=unit), "inverse"
            elif s == "high":
                delta, delta_color = t("above_target", v=f"{v - high:+.2f}", unit=unit), "normal"
            else:
                delta, delta_color = None, "off"
            cols[i % 4].metric(f"{icon} {label}", f"{v:.2f} {unit}",
                               delta=delta, delta_color=delta_color,
                               help=t("target_range", low=low, high=high, unit=unit))
            if s != "ok":
                out_of_range.append(t("out_of_range_item", zone=zone, label=label,
                                      status=t("status_" + s), value=f"{v:.2f}{unit}",
                                      low=low, high=high))

    if out_of_range:
        st.warning(t("out_of_range") + "\n\n" + "\n".join(f"- {x}" for x in out_of_range))
    else:
        st.success(t("all_in_range"))

    st.markdown(f"#### {t('history_48h')}")
    hist = sim.history
    metric = st.selectbox(t("metric"), list(sensors.METRICS),
                          format_func=lambda m: t("metric_" + m), key="sensor_metric")
    chart = hist.pivot_table(index="time", columns="zone", values=metric)
    st.line_chart(chart)

    if st.button(t("get_sensor_advice"), disabled=not HAS_AI, help=no_key_help()):
        with st.spinner(t("thinking")):
            try:
                res = ai.sensor_advice(crop, sim.summary_for_ai(), AI_LANG)
                st.markdown(new_text(res)["texts"][LANG])
                show_provider(res)
            except ai.AIUnavailable as exc:
                ai_error(exc)

# ---------- Footer ----------
st.divider()
st.caption(t("disclaimer"))
