"""Interface text in English, Chinese, Malay and Tamil.

To add a language: add its code to LANGUAGES and AI_LANGUAGE, add one more
column to every entry in STRINGS and WEATHER, and add a voice code in tts.py.
Run `python check_translations.py` afterwards to find anything missing.
"""
import re

LANGUAGES = {"en": "English", "zh": "中文", "ms": "Bahasa Melayu", "ta": "தமிழ்"}
AI_LANGUAGE = {"en": "English", "zh": "Simplified Chinese", "ms": "Malay", "ta": "Tamil"}
_ORDER = list(LANGUAGES)

# key: (English, Chinese, Malay, Tamil)
STRINGS: dict[str, tuple[str, str, str, str]] = {
    # --- General ---
    "app_title": ("Bulb", "Bulb", "Bulb", "Bulb"),
    "farm_location": ("Farm location", "农场位置", "Lokasi ladang", "பண்ணை இருப்பிடம்"),
    "main_crop": ("Main crop (optional)", "主要作物（可选）", "Tanaman utama (pilihan)",
                  "முக்கிய பயிர் (விருப்பத்தேர்வு)"),
    "keys_loaded": ("AI keys loaded:", "已加载的 AI 密钥：", "Kunci AI dimuatkan:",
                    "ஏற்றப்பட்ட AI விசைகள்:"),
    "no_key_found": ("No AI key found.", "未找到 AI 密钥。", "Tiada kunci AI ditemui.",
                     "AI விசை எதுவும் இல்லை."),
    "no_key_help": ("Add a Groq or Gemini key to your .env file to enable AI features.",
                    "请在 .env 文件中添加 Groq 或 Gemini 密钥以启用 AI 功能。",
                    "Tambah kunci Groq atau Gemini dalam fail .env untuk menggunakan ciri AI.",
                    "AI அம்சங்களைப் பயன்படுத்த .env கோப்பில் Groq அல்லது Gemini விசையைச் சேர்க்கவும்."),
    "disclaimer": ("AI suggestions only. You decide what to do. "
                   "Confirm serious problems with a local agronomist.",
                   "以上仅为 AI 建议，由您决定如何行动。严重问题请向当地农艺师确认。",
                   "Ini hanya cadangan AI. Anda yang membuat keputusan. "
                   "Sahkan masalah serius dengan pakar pertanian tempatan.",
                   "இவை AI பரிந்துரைகள் மட்டுமே. என்ன செய்வது என்பதை நீங்களே முடிவு செய்யுங்கள். "
                   "கடுமையான பிரச்சினைகளை உள்ளூர் வேளாண் நிபுணரிடம் உறுதிப்படுத்துங்கள்."),
    "answered_by": ("Answered by: {provider}", "回答来源：{provider}", "Dijawab oleh: {provider}",
                    "பதிலளித்தது: {provider}"),
    "ai_error": ("The AI could not answer. Check your API keys in .env and your internet connection.",
                 "AI 无法回答。请检查 .env 中的 API 密钥和网络连接。",
                 "AI tidak dapat menjawab. Semak kunci API dalam .env dan sambungan internet anda.",
                 "AI பதிலளிக்க முடியவில்லை. .env இல் உள்ள API விசைகளையும் இணைய இணைப்பையும் சரிபார்க்கவும்."),
    "bad_ai_answer": ("Could not read the AI's answer. Try again with a clearer photo.",
                      "无法读取 AI 的回答。请换一张更清晰的照片再试。",
                      "Jawapan AI tidak dapat dibaca. Cuba lagi dengan foto yang lebih jelas.",
                      "AI பதிலைப் படிக்க முடியவில்லை. தெளிவான புகைப்படத்துடன் மீண்டும் முயற்சிக்கவும்."),
    "analyzing": ("Analyzing...", "正在分析...", "Sedang menganalisis...", "ஆய்வு செய்கிறது..."),
    "thinking": ("Thinking...", "正在思考...", "Sedang berfikir...", "யோசிக்கிறது..."),
    "preparing": ("Preparing...", "正在准备...", "Menyediakan...", "தயாரிக்கிறது..."),
    "photo_source": ("Photo source", "照片来源", "Sumber foto", "புகைப்பட மூலம்"),
    "src_camera": ("Take photo", "拍照", "Ambil foto", "புகைப்படம் எடு"),
    "src_upload": ("Upload photo", "上传照片", "Muat naik foto", "புகைப்படத்தைப் பதிவேற்று"),
    "col_date": ("Date", "日期", "Tarikh", "தேதி"),

    "translating": ("Translating...", "正在翻译...", "Sedang menterjemah...", "மொழிபெயர்க்கிறது..."),
    "translate_failed": ("Could not translate this answer, so it is shown as the AI wrote it.",
                         "无法翻译此回答，以下为 AI 的原文。",
                         "Jawapan ini tidak dapat diterjemah, jadi ia ditunjukkan seperti yang ditulis oleh AI.",
                         "இந்தப் பதிலை மொழிபெயர்க்க முடியவில்லை, எனவே AI எழுதியபடியே காட்டப்படுகிறது."),

    "password": ("Password", "密码", "Kata laluan", "கடவுச்சொல்"),
    "log_in": ("Log in", "登录", "Log masuk", "உள்நுழை"),
    "log_out": ("Log out", "退出登录", "Log keluar", "வெளியேறு"),
    "wrong_password": ("Wrong password. Try again.", "密码错误，请重试。",
                       "Kata laluan salah. Cuba lagi.", "தவறான கடவுச்சொல். மீண்டும் முயற்சிக்கவும்."),
    "no_online_db": ("No online database is set up, so growth records and feedback will be lost "
                     "when the app restarts. Add DATABASE_URL to the app's secrets.",
                     "尚未设置在线数据库，应用重启后生长记录和反馈将会丢失。请在应用密钥中添加 DATABASE_URL。",
                     "Tiada pangkalan data dalam talian, jadi rekod pertumbuhan dan maklum balas akan "
                     "hilang apabila aplikasi dimulakan semula. Tambah DATABASE_URL dalam rahsia aplikasi.",
                     "ஆன்லைன் தரவுத்தளம் அமைக்கப்படவில்லை, எனவே பயன்பாடு மறுதொடக்கம் செய்யும்போது "
                     "வளர்ச்சிப் பதிவுகளும் கருத்துகளும் இழக்கப்படும். பயன்பாட்டின் ரகசியங்களில் "
                     "DATABASE_URL ஐச் சேர்க்கவும்."),
    "phone_tip": ("On a phone: tap » at the top left for language and farm location. Choose "
                  "\"Upload photo\" to use the back camera.",
                  "手机用户：点击左上角的 » 可设置语言和农场位置。选择“上传照片”可使用后置摄像头。",
                  "Di telefon: ketik » di kiri atas untuk bahasa dan lokasi ladang. Pilih \"Muat naik "
                  "foto\" untuk menggunakan kamera belakang.",
                  "தொலைபேசியில்: மொழி மற்றும் பண்ணை இருப்பிடத்திற்கு மேல் இடதுபுறம் உள்ள » ஐத் "
                  "தட்டவும். பின்புறக் கேமராவைப் பயன்படுத்த \"புகைப்படத்தைப் பதிவேற்று\" என்பதைத் "
                  "தேர்ந்தெடுக்கவும்."),

    "db_error": ("Could not connect to the online database, so growth records and feedback are "
                 "not available right now. The rest of the app still works.",
                 "无法连接在线数据库，因此暂时无法使用生长记录和反馈。应用的其他功能仍可正常使用。",
                 "Tidak dapat menyambung ke pangkalan data dalam talian, jadi rekod pertumbuhan dan "
                 "maklum balas tidak tersedia buat masa ini. Bahagian lain aplikasi masih berfungsi.",
                 "ஆன்லைன் தரவுத்தளத்துடன் இணைக்க முடியவில்லை, எனவே வளர்ச்சிப் பதிவுகளும் "
                 "கருத்துகளும் இப்போது கிடைக்காது. பயன்பாட்டின் மற்ற பகுதிகள் இன்னும் செயல்படும்."),
    "db_reason_brackets": ("Likely cause: DATABASE_URL still contains [YOUR-PASSWORD] or square "
                           "brackets. Replace it with the real database password, without brackets.",
                           "可能原因：DATABASE_URL 中仍有 [YOUR-PASSWORD] 或方括号。请换成真实的数据库密码，不要保留方括号。",
                           "Kemungkinan punca: DATABASE_URL masih mengandungi [YOUR-PASSWORD] atau "
                           "tanda kurung siku. Gantikan dengan kata laluan sebenar, tanpa tanda kurung.",
                           "சாத்தியமான காரணம்: DATABASE_URL இல் இன்னும் [YOUR-PASSWORD] அல்லது சதுர "
                           "அடைப்புக்குறிகள் உள்ளன. அடைப்புக்குறிகள் இல்லாமல் உண்மையான கடவுச்சொல்லை இடவும்."),
    "db_reason_direct": ("Likely cause: DATABASE_URL is the Supabase \"Direct connection\" address. "
                         "In Supabase click Connect and copy the \"Session pooler\" address instead.",
                         "可能原因：DATABASE_URL 使用的是 Supabase 的“Direct connection”地址。请在 Supabase 点击 Connect，改为复制“Session pooler”地址。",
                         "Kemungkinan punca: DATABASE_URL ialah alamat \"Direct connection\" Supabase. "
                         "Dalam Supabase, klik Connect dan salin alamat \"Session pooler\".",
                         "சாத்தியமான காரணம்: DATABASE_URL என்பது Supabase \"Direct connection\" முகவரி. "
                         "Supabase இல் Connect ஐக் கிளிக் செய்து \"Session pooler\" முகவரியை நகலெடுக்கவும்."),
    "db_reason_format": ("Likely cause: DATABASE_URL is not a valid address. It must start with "
                         "postgresql:// and be copied in full from Supabase.",
                         "可能原因：DATABASE_URL 不是有效地址。它必须以 postgresql:// 开头，并从 Supabase 完整复制。",
                         "Kemungkinan punca: DATABASE_URL bukan alamat yang sah. Ia mesti bermula "
                         "dengan postgresql:// dan disalin sepenuhnya dari Supabase.",
                         "சாத்தியமான காரணம்: DATABASE_URL சரியான முகவரி அல்ல. அது postgresql:// "
                         "என்று தொடங்க வேண்டும், Supabase இலிருந்து முழுமையாக நகலெடுக்கப்பட வேண்டும்."),
    "db_reason_password": ("Likely cause: the database password inside DATABASE_URL is wrong. "
                           "Reset it in Supabase (Project Settings, Database) and update the secret.",
                           "可能原因：DATABASE_URL 中的数据库密码错误。请在 Supabase（Project Settings → Database）重置密码并更新密钥。",
                           "Kemungkinan punca: kata laluan pangkalan data dalam DATABASE_URL salah. "
                           "Tetapkan semula di Supabase (Project Settings, Database) dan kemas kini rahsia.",
                           "சாத்தியமான காரணம்: DATABASE_URL இல் உள்ள தரவுத்தளக் கடவுச்சொல் தவறு. "
                           "Supabase இல் (Project Settings, Database) மீட்டமைத்து ரகசியத்தைப் புதுப்பிக்கவும்."),
    "db_reason_user": ("Likely cause: the user name in DATABASE_URL is wrong. For the Session pooler "
                       "it looks like postgres.abcdefghij (with your project ID).",
                       "可能原因：DATABASE_URL 中的用户名错误。Session pooler 的用户名格式为 postgres.abcdefghij（含项目 ID）。",
                       "Kemungkinan punca: nama pengguna dalam DATABASE_URL salah. Untuk Session "
                       "pooler ia seperti postgres.abcdefghij (dengan ID projek anda).",
                       "சாத்தியமான காரணம்: DATABASE_URL இல் பயனர் பெயர் தவறு. Session pooler க்கு "
                       "அது postgres.abcdefghij போல இருக்கும் (உங்கள் திட்ட ID உடன்)."),
    "db_reason_host": ("Likely cause: the server address in DATABASE_URL is wrong, or the password "
                       "contains symbols such as @ or # that break the address. Use a password with "
                       "only letters and numbers.",
                       "可能原因：DATABASE_URL 中的服务器地址错误，或密码包含 @、# 等符号导致地址出错。请使用只含字母和数字的密码。",
                       "Kemungkinan punca: alamat pelayan dalam DATABASE_URL salah, atau kata laluan "
                       "mengandungi simbol seperti @ atau # yang merosakkan alamat. Gunakan kata laluan "
                       "huruf dan nombor sahaja.",
                       "சாத்தியமான காரணம்: DATABASE_URL இல் சேவையக முகவரி தவறு, அல்லது கடவுச்சொல்லில் "
                       "@, # போன்ற குறியீடுகள் முகவரியை உடைக்கின்றன. எழுத்துகள் மற்றும் எண்கள் மட்டும் "
                       "கொண்ட கடவுச்சொல்லைப் பயன்படுத்தவும்."),
    "db_reason_timeout": ("Likely cause: the Supabase project is paused, or the address is wrong. "
                          "Open the project on supabase.com and click Restore if it is paused.",
                          "可能原因：Supabase 项目已暂停，或地址错误。请在 supabase.com 打开项目，如已暂停请点击 Restore。",
                          "Kemungkinan punca: projek Supabase dijeda, atau alamat salah. Buka projek di "
                          "supabase.com dan klik Restore jika ia dijeda.",
                          "சாத்தியமான காரணம்: Supabase திட்டம் இடைநிறுத்தப்பட்டுள்ளது, அல்லது முகவரி "
                          "தவறு. supabase.com இல் திட்டத்தைத் திறந்து, இடைநிறுத்தப்பட்டிருந்தால் Restore "
                          "ஐக் கிளிக் செய்யவும்."),
    "db_reason_driver": ("Likely cause: the database package is not installed. Make sure "
                         "requirements.txt includes psycopg[binary] and reboot the app.",
                         "可能原因：未安装数据库软件包。请确认 requirements.txt 包含 psycopg[binary]，然后重启应用。",
                         "Kemungkinan punca: pakej pangkalan data tidak dipasang. Pastikan "
                         "requirements.txt mengandungi psycopg[binary] dan mulakan semula aplikasi.",
                         "சாத்தியமான காரணம்: தரவுத்தளத் தொகுப்பு நிறுவப்படவில்லை. requirements.txt "
                         "இல் psycopg[binary] உள்ளதை உறுதிசெய்து பயன்பாட்டை மறுதொடக்கம் செய்யவும்."),
    "db_reason_other": ("Check DATABASE_URL in the app's secrets (see DEPLOY.md, Part 1). The full "
                        "error is in the app logs (Manage app).",
                        "请检查应用密钥中的 DATABASE_URL（见 DEPLOY.md 第 1 部分）。完整错误信息在应用日志中（Manage app）。",
                        "Semak DATABASE_URL dalam rahsia aplikasi (lihat DEPLOY.md, Bahagian 1). "
                        "Ralat penuh ada dalam log aplikasi (Manage app).",
                        "பயன்பாட்டின் ரகசியங்களில் DATABASE_URL ஐச் சரிபார்க்கவும் (DEPLOY.md, பகுதி 1). "
                        "முழுப் பிழை பயன்பாட்டுப் பதிவுகளில் உள்ளது (Manage app)."),

    # --- Tabs ---
    "tab_scan": ("Scan plant", "扫描植物", "Imbas tanaman", "தாவர ஸ்கேன்"),
    "tab_batch": ("Batch scan", "批量扫描", "Imbas berkelompok", "தொகுப்பு ஸ்கேன்"),
    "tab_growth": ("Growth tracker", "生长记录", "Penjejak pertumbuhan", "வளர்ச்சி கண்காணிப்பு"),
    "tab_care": ("Care routines", "护理方案", "Rutin penjagaan", "பராமரிப்பு முறைகள்"),
    "tab_weather": ("Weather", "天气", "Cuaca", "வானிலை"),
    "tab_sensors": ("Soil & water sensors", "土壤与水质传感器", "Sensor tanah & air",
                    "மண் & நீர் உணரிகள்"),

    # --- Read aloud ---
    "read_aloud": ("🔊 Read care routine aloud", "🔊 朗读护理方案", "🔊 Bacakan rutin penjagaan",
                   "🔊 பராமரிப்பு முறையை உரக்கப் படி"),
    "read_aloud_help": ("The AI assistant reads the care routine to you in the selected language. "
                        "Needs internet.",
                        "AI 助手会用所选语言为您朗读护理方案。需要联网。",
                        "Pembantu AI akan membacakan rutin penjagaan dalam bahasa yang dipilih. "
                        "Memerlukan internet.",
                        "தேர்ந்தெடுத்த மொழியில் AI உதவியாளர் பராமரிப்பு முறையை உங்களுக்குப் படித்துக் "
                        "காட்டும். இணையம் தேவை."),
    "preparing_audio": ("Preparing audio...", "正在准备语音...", "Menyediakan audio...",
                        "ஒலியைத் தயாரிக்கிறது..."),
    "tts_missing": ("Read-aloud needs the gTTS package. Run: pip install -r requirements.txt",
                    "朗读功能需要 gTTS 软件包。请运行：pip install -r requirements.txt",
                    "Fungsi bacaan memerlukan pakej gTTS. Jalankan: pip install -r requirements.txt",
                    "உரக்கப் படிக்க gTTS தொகுப்பு தேவை. இயக்கவும்: pip install -r requirements.txt"),
    "tts_error": ("Could not create the audio. Check your internet connection.",
                  "无法生成语音。请检查网络连接。",
                  "Audio tidak dapat dihasilkan. Semak sambungan internet anda.",
                  "ஒலியை உருவாக்க முடியவில்லை. இணைய இணைப்பைச் சரிபார்க்கவும்."),
    "tts_intro": ("Hello! Here is the care routine for your {name}.",
                  "您好！以下是您的{name}的护理方案。",
                  "Helo! Ini rutin penjagaan untuk {name} anda.",
                  "வணக்கம்! உங்கள் {name} தாவரத்திற்கான பராமரிப்பு முறை இதோ."),

    # --- Scan plant ---
    "scan_title": ("Identify a plant and check its health", "识别植物并检查健康状况",
                   "Kenal pasti tanaman dan semak kesihatannya",
                   "தாவரத்தை அடையாளம் கண்டு அதன் ஆரோக்கியத்தைச் சரிபார்க்கவும்"),
    "take_photo": ("Take a clear photo of the leaves", "拍一张清晰的叶片照片",
                   "Ambil foto daun yang jelas", "இலைகளின் தெளிவான புகைப்படம் எடுக்கவும்"),
    "upload_photo": ("Upload a plant photo", "上传植物照片", "Muat naik foto tanaman",
                     "தாவரப் புகைப்படத்தைப் பதிவேற்றவும்"),
    "analyze_plant": ("Analyze plant", "分析植物", "Analisis tanaman", "தாவரத்தை ஆய்வு செய்"),
    "no_plant_found": ("No clear plant found.", "未找到清晰的植物。",
                       "Tiada tanaman yang jelas ditemui.", "தெளிவான தாவரம் எதுவும் கிடைக்கவில்லை."),
    "your_photo": ("Your photo", "您的照片", "Foto anda", "உங்கள் புகைப்படம்"),
    "example_photo": ("Example photo: {name}", "示例照片：{name}", "Contoh foto: {name}",
                      "மாதிரிப் புகைப்படம்: {name}"),
    "finding_example": ("Finding an example photo...", "正在查找示例照片...", "Mencari contoh foto...",
                        "மாதிரிப் புகைப்படத்தைத் தேடுகிறது..."),
    "photo_credit": ("Photo: {source} · {credit}", "照片：{source} · {credit}",
                     "Foto: {source} · {credit}", "புகைப்படம்: {source} · {credit}"),
    "more_info": ("More info", "更多信息", "Maklumat lanjut", "மேலும் தகவல்"),
    "no_example_photo": ("No example photo found for this plant.", "未找到该植物的示例照片。",
                         "Tiada contoh foto ditemui untuk tanaman ini.",
                         "இந்தத் தாவரத்திற்கு மாதிரிப் புகைப்படம் கிடைக்கவில்லை."),
    "compare_hint": ("Compare the two photos. Do they look like the same plant?",
                     "请对比两张照片，它们看起来是同一种植物吗？",
                     "Bandingkan kedua-dua foto. Adakah ia kelihatan seperti tanaman yang sama?",
                     "இரண்டு புகைப்படங்களையும் ஒப்பிடுங்கள். அவை ஒரே தாவரம் போல் தெரிகிறதா?"),
    "plant": ("Plant", "植物", "Tanaman", "தாவரம்"),
    "health": ("Health", "健康状况", "Kesihatan", "ஆரோக்கியம்"),
    "confidence": ("confidence {value}%", "置信度 {value}%", "keyakinan {value}%",
                   "நம்பகத்தன்மை {value}%"),
    "severity": ("Severity: {value}", "严重程度：{value}", "Tahap keterukan: {value}",
                 "தீவிரம்: {value}"),
    "sev_none": ("none", "无", "tiada", "இல்லை"),
    "sev_mild": ("mild", "轻微", "ringan", "லேசானது"),
    "sev_moderate": ("moderate", "中等", "sederhana", "மிதமானது"),
    "sev_severe": ("severe", "严重", "teruk", "கடுமையானது"),
    "health_healthy": ("Healthy", "健康", "Sihat", "ஆரோக்கியமானது"),
    "health_stressed": ("Stressed", "受胁迫", "Tertekan", "அழுத்தத்தில் உள்ளது"),
    "health_sick": ("Sick", "患病", "Sakit", "நோயுற்றது"),
    "health_unclear": ("Unclear", "不确定", "Tidak jelas", "தெளிவில்லை"),
    "needs_care": ("This plant likely needs extra care.", "这株植物可能需要额外照顾。",
                   "Tanaman ini mungkin memerlukan penjagaan tambahan.",
                   "இந்தத் தாவரத்திற்குக் கூடுதல் பராமரிப்பு தேவைப்படலாம்."),
    "problems": ("Possible problems", "可能的问题", "Kemungkinan masalah",
                 "சாத்தியமான பிரச்சினைகள்"),
    "suggested_actions": ("Suggested actions (your decision)", "建议措施（由您决定）",
                          "Tindakan dicadangkan (keputusan anda)",
                          "பரிந்துரைக்கப்பட்ட செயல்கள் (உங்கள் முடிவு)"),
    "care_routine_species": ("Care routine for this species", "该品种的护理方案",
                             "Rutin penjagaan untuk spesies ini", "இந்த இனத்திற்கான பராமரிப்பு முறை"),
    "care_watering": ("Watering", "浇水", "Penyiraman", "நீர்ப்பாசனம்"),
    "care_sunlight": ("Sunlight", "光照", "Cahaya matahari", "சூரிய ஒளி"),
    "care_soil_and_fertilizer": ("Soil and fertilizer", "土壤与施肥", "Tanah dan baja",
                                 "மண் மற்றும் உரம்"),
    "care_pruning": ("Pruning", "修剪", "Pemangkasan", "கத்தரித்தல்"),
    "care_pest_and_disease_watch": ("Pest and disease watch", "病虫害监测",
                                    "Pemantauan perosak dan penyakit",
                                    "பூச்சி மற்றும் நோய் கண்காணிப்பு"),
    "care_harvest_or_seasonal_notes": ("Harvest and seasonal notes", "收获与季节提示",
                                       "Nota penuaian dan musim",
                                       "அறுவடை மற்றும் பருவக் குறிப்புகள்"),
    "fun_fact": ("Fun fact", "趣味小知识", "Fakta menarik", "சுவாரஸ்யமான தகவல்"),
    "companion_plants": ("Companion plants (grow well together)", "伴生植物（适合一起种植）",
                         "Tanaman pendamping (sesuai ditanam bersama)",
                         "துணைத் தாவரங்கள் (ஒன்றாக நன்கு வளரும்)"),
    "avoid_planting": ("Avoid planting nearby", "避免在附近种植", "Elakkan menanam berdekatan",
                       "அருகில் நடுவதைத் தவிர்க்கவும்"),
    "weather_aware": ("Advice for the upcoming weather in {place}", "针对{place}未来天气的建议",
                      "Nasihat untuk cuaca akan datang di {place}",
                      "{place} இல் வரவிருக்கும் வானிலைக்கான ஆலோசனை"),
    "weather_checked": ("This advice takes the 7-day forecast for {place} into account.",
                        "以上建议已考虑{place}未来 7 天的天气预报。",
                        "Nasihat ini mengambil kira ramalan cuaca 7 hari untuk {place}.",
                        "இந்த ஆலோசனை {place} க்கான 7 நாள் வானிலை முன்னறிவிப்பைக் கருத்தில் கொள்கிறது."),
    "no_weather_for_scan": ("The weather forecast could not be loaded, so this advice does not "
                            "consider upcoming weather. Check the farm location in the sidebar.",
                            "无法加载天气预报，因此以上建议未考虑未来天气。请检查侧边栏中的农场位置。",
                            "Ramalan cuaca tidak dapat dimuatkan, jadi nasihat ini tidak mengambil kira "
                            "cuaca akan datang. Semak lokasi ladang di bar sisi.",
                            "வானிலை முன்னறிவிப்பை ஏற்ற முடியவில்லை, எனவே இந்த ஆலோசனை வரவிருக்கும் "
                            "வானிலையைக் கருத்தில் கொள்ளவில்லை. பக்கப்பட்டியில் பண்ணை இருப்பிடத்தைச் "
                            "சரிபார்க்கவும்."),
    "checking_weather": ("Checking the weather forecast...", "正在查看天气预报...",
                         "Menyemak ramalan cuaca...", "வானிலை முன்னறிவிப்பைச் சரிபார்க்கிறது..."),
    "expert_help": ("When to get expert help:", "何时寻求专家帮助：",
                    "Bila perlu mendapatkan bantuan pakar:", "நிபுணர் உதவி எப்போது தேவை:"),
    "low_confidence": ("Low confidence. Take another photo or ask an expert.",
                       "置信度较低。请再拍一张照片或咨询专家。",
                       "Keyakinan rendah. Ambil foto lain atau tanya pakar.",
                       "நம்பகத்தன்மை குறைவு. இன்னொரு புகைப்படம் எடுக்கவும் அல்லது நிபுணரிடம் கேளுங்கள்."),

    # --- Identification feedback ---
    "fb_question": ("Is this identification correct?", "这个识别结果正确吗？",
                    "Adakah pengecaman ini betul?", "இந்த அடையாளம் சரியானதா?"),
    "fb_yes": ("✅ Yes, correct", "✅ 正确", "✅ Ya, betul", "✅ ஆம், சரி"),
    "fb_no": ("❌ No, wrong", "❌ 不正确", "❌ Tidak, salah", "❌ இல்லை, தவறு"),
    "fb_correct_name": ("What is the correct plant? (optional)", "正确的植物是什么？（可选）",
                        "Apakah tanaman yang betul? (pilihan)",
                        "சரியான தாவரம் எது? (விருப்பத்தேர்வு)"),
    "fb_correct_ph": ("e.g. chilli, okra", "例如：辣椒、秋葵", "cth. cili, bendi",
                      "எ.கா. மிளகாய், வெண்டை"),
    "fb_submit": ("Send feedback", "提交反馈", "Hantar maklum balas", "கருத்தை அனுப்பு"),
    "fb_thanks": ("Thank you! Your feedback was saved.", "谢谢！您的反馈已保存。",
                  "Terima kasih! Maklum balas anda telah disimpan.",
                  "நன்றி! உங்கள் கருத்து சேமிக்கப்பட்டது."),
    "fb_thanks_wrong": ('Thank you! Feedback saved. Open the Care routines tab to get advice '
                        'for "{name}".',
                        "谢谢！反馈已保存。打开“护理方案”标签可获取“{name}”的建议。",
                        'Terima kasih! Maklum balas disimpan. Buka tab Rutin penjagaan untuk '
                        'nasihat bagi "{name}".',
                        'நன்றி! கருத்து சேமிக்கப்பட்டது. "{name}" க்கான ஆலோசனைக்கு பராமரிப்பு '
                        'முறைகள் தாவலைத் திறக்கவும்.'),
    "fb_history": ("📊 Identification feedback history", "📊 识别反馈记录",
                   "📊 Sejarah maklum balas pengecaman", "📊 அடையாளக் கருத்து வரலாறு"),
    "fb_none": ("No feedback yet.", "暂无反馈。", "Belum ada maklum balas.",
                "இன்னும் கருத்து இல்லை."),
    "fb_accuracy": ("Correct identifications", "识别正确率", "Pengecaman betul",
                    "சரியான அடையாளங்கள்"),
    "fb_accuracy_help": ("Based on the feedback you gave.", "根据您提供的反馈计算。",
                         "Berdasarkan maklum balas yang anda berikan.",
                         "நீங்கள் அளித்த கருத்தின் அடிப்படையில்."),
    "fb_counts": ("{correct} of {total} were correct", "{total} 次中有 {correct} 次正确",
                  "{correct} daripada {total} betul", "{total} இல் {correct} சரி"),
    "col_ai_said": ("AI said", "AI 识别为", "Kata AI", "AI கூறியது"),
    "col_correct": ("Correct?", "是否正确", "Betul?", "சரியா?"),
    "col_farmer_said": ("Farmer said", "农民填写", "Kata petani", "விவசாயி கூறியது"),

    # --- Batch scan ---
    "batch_title": ("Scan many photos at once", "一次扫描多张照片", "Imbas banyak foto sekaligus",
                    "பல புகைப்படங்களை ஒரே நேரத்தில் ஸ்கேன் செய்"),
    "batch_caption": ("Upload a batch of plant photos. Each one is identified and checked for "
                      "health, then summarized in a table you can download.",
                      "上传一批植物照片。每张照片都会被识别并检查健康状况，结果汇总成可下载的表格。",
                      "Muat naik sekumpulan foto tanaman. Setiap foto dikenal pasti dan disemak "
                      "kesihatannya, kemudian diringkaskan dalam jadual yang boleh dimuat turun.",
                      "தாவரப் புகைப்படங்களின் தொகுப்பைப் பதிவேற்றவும். ஒவ்வொன்றும் அடையாளம் "
                      "காணப்பட்டு ஆரோக்கியம் சரிபார்க்கப்படும், பின்னர் பதிவிறக்கக்கூடிய அட்டவணையில் "
                      "சுருக்கப்படும்."),
    "add_photos_by": ("Add photos by", "添加照片方式", "Tambah foto melalui",
                      "புகைப்படங்களைச் சேர்க்கும் முறை"),
    "batch_folder": ("Folder", "文件夹", "Folder", "கோப்புறை"),
    "batch_files": ("Individual files", "单个文件", "Fail individu", "தனிக் கோப்புகள்"),
    "choose_folder": ("Choose a folder of plant photos", "选择植物照片文件夹",
                      "Pilih folder foto tanaman", "தாவரப் புகைப்படக் கோப்புறையைத் தேர்ந்தெடுக்கவும்"),
    "choose_folder_help": ("Select one folder. Every photo inside it is included.",
                           "选择一个文件夹，其中所有照片都会被包含。",
                           "Pilih satu folder. Semua foto di dalamnya akan dimasukkan.",
                           "ஒரு கோப்புறையைத் தேர்ந்தெடுக்கவும். அதிலுள்ள எல்லாப் புகைப்படங்களும் "
                           "சேர்க்கப்படும்."),
    "upload_photos": ("Upload plant photos", "上传植物照片", "Muat naik foto tanaman",
                      "தாவரப் புகைப்படங்களைப் பதிவேற்றவும்"),
    "photos_ready": ("{n} photo(s) ready.", "已准备 {n} 张照片。", "{n} foto sedia.",
                     "{n} புகைப்படம்(கள்) தயார்."),
    "skipped_files": ("Skipped {n} non-image file(s).", "已跳过 {n} 个非图片文件。",
                      "{n} fail bukan imej dilangkau.",
                      "படம் அல்லாத {n} கோப்பு(கள்) தவிர்க்கப்பட்டன."),
    "no_photos_found": ("No photos (jpg, png, webp) found in that selection.",
                        "所选内容中没有照片（jpg、png、webp）。",
                        "Tiada foto (jpg, png, webp) dalam pilihan itu.",
                        "அந்தத் தேர்வில் புகைப்படங்கள் (jpg, png, webp) இல்லை."),
    "col_photo": ("Photo", "照片", "Foto", "புகைப்படம்"),
    "col_plant": ("Plant", "植物", "Tanaman", "தாவரம்"),
    "col_health": ("Health", "健康状况", "Kesihatan", "ஆரோக்கியம்"),
    "col_severity": ("Severity", "严重程度", "Keterukan", "தீவிரம்"),
    "col_confidence": ("Confidence %", "置信度 %", "Keyakinan %", "நம்பகத்தன்மை %"),
    "col_problems": ("Problems", "问题", "Masalah", "பிரச்சினைகள்"),
    "analyze_all": ("Analyze all photos", "分析所有照片", "Analisis semua foto",
                    "எல்லாப் புகைப்படங்களையும் ஆய்வு செய்"),
    "starting": ("Starting...", "正在开始...", "Memulakan...", "தொடங்குகிறது..."),
    "analyzing_n": ("Analyzing {i}/{n}: {name}", "正在分析 {i}/{n}：{name}",
                    "Menganalisis {i}/{n}: {name}", "ஆய்வு செய்கிறது {i}/{n}: {name}"),
    "ai_unavailable": ("AI unavailable", "AI 不可用", "AI tidak tersedia", "AI கிடைக்கவில்லை"),
    "unreadable_answer": ("Could not read answer", "无法读取回答", "Jawapan tidak dapat dibaca",
                          "பதிலைப் படிக்க முடியவில்லை"),
    "needs_attention": ("Needs attention", "需要关注", "Perlu perhatian", "கவனம் தேவை"),
    "unclear_errors": ("Unclear / errors", "不确定/错误", "Tidak jelas / ralat",
                       "தெளிவில்லை / பிழைகள்"),
    "download_csv": ("Download report (CSV)", "下载报告（CSV）", "Muat turun laporan (CSV)",
                     "அறிக்கையைப் பதிவிறக்கு (CSV)"),
    "per_photo_details": ("See per-photo details", "查看每张照片的详情", "Lihat butiran setiap foto",
                          "ஒவ்வொரு புகைப்படத்தின் விவரங்களைப் பார்"),

    # --- Growth tracker ---
    "growth_title": ("Track how your plants are growing", "记录植物的生长情况",
                     "Jejak pertumbuhan tanaman anda", "உங்கள் தாவரங்களின் வளர்ச்சியைக் கண்காணிக்கவும்"),
    "growth_caption": ("Record plant height by measuring it yourself or by taking a photo for the "
                       "AI to estimate. Records are saved on this computer.",
                       "您可以亲自测量植物高度，或拍照让 AI 估算。记录保存在本机上。",
                       "Rekod ketinggian tanaman dengan mengukur sendiri atau mengambil foto untuk "
                       "dianggarkan oleh AI. Rekod disimpan dalam komputer ini.",
                       "தாவர உயரத்தை நீங்களே அளந்து அல்லது AI மதிப்பிட புகைப்படம் எடுத்துப் பதிவு "
                       "செய்யுங்கள். பதிவுகள் இந்தக் கணினியில் சேமிக்கப்படும்."),
    "growth_caption_online": ("Record plant height by measuring it yourself or by taking a photo "
                              "for the AI to estimate. Records are saved in the online database "
                              "and shared by everyone who uses this app.",
                              "您可以亲自测量植物高度，或拍照让 AI 估算。记录保存在在线数据库中，所有使用本应用的人都能看到。",
                              "Rekod ketinggian tanaman dengan mengukur sendiri atau mengambil foto "
                              "untuk dianggarkan oleh AI. Rekod disimpan dalam pangkalan data dalam "
                              "talian dan dikongsi oleh semua pengguna aplikasi ini.",
                              "தாவர உயரத்தை நீங்களே அளந்து அல்லது AI மதிப்பிட புகைப்படம் எடுத்துப் "
                              "பதிவு செய்யுங்கள். பதிவுகள் ஆன்லைன் தரவுத்தளத்தில் சேமிக்கப்பட்டு, இந்தப் "
                              "பயன்பாட்டைப் பயன்படுத்தும் அனைவருடனும் பகிரப்படும்."),
    "add_plant": ("Add a plant to track", "添加要记录的植物", "Tambah tanaman untuk dijejak",
                  "கண்காணிக்க ஒரு தாவரத்தைச் சேர்க்கவும்"),
    "plant_name": ("Name for this plant or bed", "植物或苗床名称", "Nama untuk tanaman atau batas ini",
                   "இந்தத் தாவரம் அல்லது பாத்தியின் பெயர்"),
    "plant_name_ph": ("e.g. Tomato bed 1", "例如：番茄苗床 1", "cth. Batas tomato 1",
                      "எ.கா. தக்காளிப் பாத்தி 1"),
    "plant_species": ("Plant species", "植物品种", "Spesies tanaman", "தாவர இனம்"),
    "add_plant_btn": ("Add plant", "添加植物", "Tambah tanaman", "தாவரத்தைச் சேர்"),
    "name_required": ("Please enter a name.", "请输入名称。", "Sila masukkan nama.",
                      "பெயரை உள்ளிடவும்."),
    "plant_exists": ("A plant with that name already exists.", "已存在同名植物。",
                     "Tanaman dengan nama itu sudah wujud.",
                     "அந்தப் பெயரில் ஏற்கெனவே ஒரு தாவரம் உள்ளது."),
    "no_plants": ("Add your first plant above to start tracking.", "请先在上方添加第一株植物以开始记录。",
                  "Tambah tanaman pertama anda di atas untuk mula menjejak.",
                  "கண்காணிப்பைத் தொடங்க மேலே உங்கள் முதல் தாவரத்தைச் சேர்க்கவும்."),
    "choose_plant": ("Plant", "植物", "Tanaman", "தாவரம்"),
    "add_measurement": ("Add a height measurement", "添加高度记录", "Tambah ukuran ketinggian",
                        "உயர அளவீட்டைச் சேர்க்கவும்"),
    "how_measure": ("How do you want to measure?", "您想如何测量？", "Bagaimana anda mahu mengukur?",
                    "எப்படி அளக்க விரும்புகிறீர்கள்?"),
    "method_manual": ("Measured by hand", "手动测量", "Diukur sendiri", "கையால் அளந்தது"),
    "method_photo": ("Estimated from photo", "根据照片估算", "Dianggar daripada foto",
                     "புகைப்படத்திலிருந்து மதிப்பிடப்பட்டது"),
    "measure_date": ("Date measured", "测量日期", "Tarikh diukur", "அளந்த தேதி"),
    "note_optional": ("Note (optional)", "备注（可选）", "Catatan (pilihan)",
                      "குறிப்பு (விருப்பத்தேர்வு)"),
    "height_cm": ("Height (cm)", "高度（厘米）", "Ketinggian (cm)", "உயரம் (செ.மீ.)"),
    "save_measurement": ("Save measurement", "保存记录", "Simpan ukuran", "அளவீட்டைச் சேமி"),
    "height_positive": ("Height must be more than 0 cm.", "高度必须大于 0 厘米。",
                        "Ketinggian mesti lebih daripada 0 cm.",
                        "உயரம் 0 செ.மீ.-க்கு மேல் இருக்க வேண்டும்."),
    "saved": ("Saved", "已保存", "Disimpan", "சேமிக்கப்பட்டது"),
    "take_growth_photo": ("Take a photo of the whole plant", "拍摄整株植物",
                          "Ambil foto seluruh tanaman", "முழுத் தாவரத்தையும் புகைப்படம் எடுக்கவும்"),
    "upload_growth_photo": ("Upload a photo of the whole plant", "上传整株植物的照片",
                            "Muat naik foto seluruh tanaman",
                            "முழுத் தாவரத்தின் புகைப்படத்தைப் பதிவேற்றவும்"),
    "reference_object": ("What is next to the plant for scale?", "植物旁边放了什么作为参照？",
                         "Apa yang ada di sebelah tanaman sebagai ukuran?",
                         "அளவுக்காகத் தாவரத்தின் அருகில் என்ன உள்ளது?"),
    "ref_ruler": ("A ruler or measuring stick (best)", "尺子或量杆（最准确）",
                  "Pembaris atau kayu pengukur (terbaik)", "அளவுகோல் அல்லது அளவுக் குச்சி (சிறந்தது)"),
    "ref_object": ("An object of known height", "已知高度的物体", "Objek yang diketahui ketinggiannya",
                   "உயரம் தெரிந்த ஒரு பொருள்"),
    "ref_none": ("Nothing (rough estimate only)", "没有（仅粗略估算）",
                 "Tiada (anggaran kasar sahaja)", "எதுவும் இல்லை (தோராயமான மதிப்பீடு மட்டும்)"),
    "ref_size_cm": ("Height of that object (cm)", "该物体的高度（厘米）", "Ketinggian objek itu (cm)",
                    "அந்தப் பொருளின் உயரம் (செ.மீ.)"),
    "photo_tip": ("Tip: take the photo from the side, level with the middle of the plant, with "
                  "the whole plant and the reference in view.",
                  "提示：从侧面、与植物中部齐平拍摄，确保整株植物和参照物都在画面中。",
                  "Petua: ambil foto dari sisi, separas bahagian tengah tanaman, dengan seluruh "
                  "tanaman dan objek rujukan kelihatan.",
                  "குறிப்பு: தாவரத்தின் நடுப்பகுதிக்கு நேராகப் பக்கவாட்டில் இருந்து, முழுத் "
                  "தாவரமும் ஒப்பீட்டுப் பொருளும் தெரியும்படி புகைப்படம் எடுக்கவும்."),
    "estimate_height": ("Estimate height", "估算高度", "Anggar ketinggian", "உயரத்தை மதிப்பிடு"),
    "ai_estimate": ("AI estimate: {h} cm (confidence {conf}%)", "AI 估算：{h} 厘米（置信度 {conf}%）",
                    "Anggaran AI: {h} cm (keyakinan {conf}%)",
                    "AI மதிப்பீடு: {h} செ.மீ. (நம்பகத்தன்மை {conf}%)"),
    "no_height_estimate": ("The AI could not estimate the height from this photo. You can type "
                           "the height yourself below.",
                           "AI 无法从这张照片估算高度。您可以在下方自行输入。",
                           "AI tidak dapat menganggar ketinggian daripada foto ini. Anda boleh "
                           "menaip ketinggian sendiri di bawah.",
                           "இந்தப் புகைப்படத்திலிருந்து AI உயரத்தை மதிப்பிட முடியவில்லை. கீழே "
                           "நீங்களே உயரத்தை உள்ளிடலாம்."),
    "confirm_height": ("Height to save (cm). Correct it if needed.",
                       "要保存的高度（厘米），如有需要请修改。",
                       "Ketinggian untuk disimpan (cm). Betulkan jika perlu.",
                       "சேமிக்க வேண்டிய உயரம் (செ.மீ.). தேவைப்பட்டால் திருத்தவும்."),
    "growth_history": ("Growth history: {name}", "生长记录：{name}", "Sejarah pertumbuhan: {name}",
                       "வளர்ச்சி வரலாறு: {name}"),
    "no_measurements": ("No measurements yet.", "暂无记录。", "Belum ada ukuran.",
                        "இன்னும் அளவீடுகள் இல்லை."),
    "latest_height": ("Latest height", "最新高度", "Ketinggian terkini", "சமீபத்திய உயரம்"),
    "total_growth": ("Total growth", "总生长量", "Jumlah pertumbuhan", "மொத்த வளர்ச்சி"),
    "growth_per_week": ("Average growth per week", "平均每周生长", "Purata pertumbuhan seminggu",
                        "வாராந்திர சராசரி வளர்ச்சி"),
    "growth_per_week_help": ("From the first to the latest measurement.", "从第一次到最近一次记录计算。",
                             "Dari ukuran pertama hingga terkini.",
                             "முதல் அளவீட்டிலிருந்து சமீபத்திய அளவீடு வரை."),
    "col_method": ("Method", "方式", "Kaedah", "முறை"),
    "col_ai_estimate": ("AI estimate (cm)", "AI 估算（厘米）", "Anggaran AI (cm)",
                        "AI மதிப்பீடு (செ.மீ.)"),
    "col_note": ("Note", "备注", "Catatan", "குறிப்பு"),
    "growth_photos": ("Growth photos ({n})", "生长照片（{n}）", "Foto pertumbuhan ({n})",
                      "வளர்ச்சிப் புகைப்படங்கள் ({n})"),
    "assess_growth": ("Ask AI: is this growth normal?", "问 AI：生长是否正常？",
                      "Tanya AI: adakah pertumbuhan ini normal?",
                      "AI-யிடம் கேள்: இந்த வளர்ச்சி இயல்பானதா?"),
    "manage_records": ("Delete records", "删除记录", "Padam rekod", "பதிவுகளை நீக்கு"),
    "choose_measurement": ("Measurement", "记录", "Ukuran", "அளவீடு"),
    "delete_measurement": ("Delete this measurement", "删除该记录", "Padam ukuran ini",
                           "இந்த அளவீட்டை நீக்கு"),
    "confirm_delete_plant": ('Yes, delete "{name}" and all its records',
                             "是的，删除“{name}”及其所有记录",
                             'Ya, padam "{name}" dan semua rekodnya',
                             'ஆம், "{name}" மற்றும் அதன் எல்லாப் பதிவுகளையும் நீக்கு'),
    "delete_plant": ("Delete plant", "删除植物", "Padam tanaman", "தாவரத்தை நீக்கு"),

    # --- Care routines ---
    "care_title": ("Care routine by plant species", "按植物品种查看护理方案",
                   "Rutin penjagaan mengikut spesies", "தாவர இன வாரியான பராமரிப்பு முறை"),
    "species_ph": ("e.g. tomato, chilli, durian", "例如：番茄、辣椒、榴莲", "cth. tomato, cili, durian",
                   "எ.கா. தக்காளி, மிளகாய், துரியன்"),
    "get_care": ("Get care routine", "获取护理方案", "Dapatkan rutin penjagaan",
                 "பராமரிப்பு முறையைப் பெறு"),

    # --- Weather ---
    "weather_title": ("Weather warnings: {place}", "天气预警：{place}", "Amaran cuaca: {place}",
                      "வானிலை எச்சரிக்கைகள்: {place}"),
    "now": ("Now", "当前", "Sekarang", "இப்போது"),
    "humidity": ("Humidity", "湿度", "Kelembapan", "ஈரப்பதம்"),
    "wind": ("Wind", "风速", "Angin", "காற்று"),
    "no_weather_warnings": ("No weather warnings in the 7-day forecast.", "未来 7 天预报中没有天气预警。",
                            "Tiada amaran cuaca dalam ramalan 7 hari.",
                            "7 நாள் முன்னறிவிப்பில் வானிலை எச்சரிக்கைகள் இல்லை."),
    "conditions": ("Conditions", "天气状况", "Keadaan", "நிலைமை"),
    "low": ("Low", "最低", "Rendah", "குறைந்தபட்சம்"),
    "high": ("High", "最高", "Tinggi", "அதிகபட்சம்"),
    "rain": ("Rain", "降雨", "Hujan", "மழை"),
    "rain_chance": ("Rain chance", "降雨概率", "Peluang hujan", "மழை வாய்ப்பு"),
    "forecast_source": ("Forecast data: Open-Meteo for {place}.", "预报数据：Open-Meteo（{place}）。",
                        "Data ramalan: Open-Meteo untuk {place}.",
                        "முன்னறிவிப்புத் தரவு: {place} க்கான Open-Meteo."),
    "get_weather_advice": ("Get weather advice", "获取天气建议", "Dapatkan nasihat cuaca",
                           "வானிலை ஆலோசனையைப் பெறு"),
    "weather_error": ("Could not load weather. Check the location name and your internet connection.",
                      "无法加载天气。请检查地点名称和网络连接。",
                      "Cuaca tidak dapat dimuatkan. Semak nama lokasi dan sambungan internet anda.",
                      "வானிலையை ஏற்ற முடியவில்லை. இருப்பிடப் பெயரையும் இணைய இணைப்பையும் சரிபார்க்கவும்."),
    "warn_frost": ("Frost risk on {date}: low of {value}°C", "{date} 有霜冻风险：最低 {value}°C",
                   "Risiko fros pada {date}: suhu terendah {value}°C",
                   "{date} அன்று உறைபனி அபாயம்: குறைந்தபட்சம் {value}°C"),
    "warn_heat": ("Heat stress on {date}: high of {value}°C", "{date} 有高温胁迫：最高 {value}°C",
                  "Tekanan haba pada {date}: suhu tertinggi {value}°C",
                  "{date} அன்று வெப்ப அழுத்தம்: அதிகபட்சம் {value}°C"),
    "warn_rain": ("Heavy rain on {date}: {value} mm (flooding/runoff risk)",
                  "{date} 有大雨：{value} 毫米（有积水/径流风险）",
                  "Hujan lebat pada {date}: {value} mm (risiko banjir/air larian)",
                  "{date} அன்று கனமழை: {value} மி.மீ. (வெள்ளம்/நீரோட்ட அபாயம்)"),
    "warn_wind": ("Strong wind on {date}: up to {value} km/h", "{date} 有强风：最高 {value} 公里/小时",
                  "Angin kencang pada {date}: sehingga {value} km/j",
                  "{date} அன்று பலத்த காற்று: மணிக்கு {value} கி.மீ. வரை"),
    "warn_dry": ("Dry spell: little or no rain for the last {value} forecast days",
                 "干旱期：预报最后 {value} 天几乎无雨",
                 "Musim kering: sedikit atau tiada hujan untuk {value} hari terakhir ramalan",
                 "வறட்சிக் காலம்: முன்னறிவிப்பின் கடைசி {value} நாட்களில் மழை குறைவு அல்லது இல்லை"),

    # --- Sensors ---
    "sensors_title": ("Soil and water sensors", "土壤与水质传感器", "Sensor tanah dan air",
                      "மண் மற்றும் நீர் உணரிகள்"),
    "sensors_caption": ("Simulated data. No real sensors are connected yet.",
                        "模拟数据，尚未连接真实传感器。",
                        "Data simulasi. Belum ada sensor sebenar disambungkan.",
                        "உருவகப்படுத்தப்பட்ட தரவு. உண்மையான உணரிகள் இன்னும் இணைக்கப்படவில்லை."),
    "take_readings": ("Take new readings", "读取新数据", "Ambil bacaan baharu", "புதிய அளவீடுகளை எடு"),
    "metric_soil_moisture": ("Soil moisture", "土壤湿度", "Kelembapan tanah", "மண் ஈரப்பதம்"),
    "metric_nitrogen": ("Nitrogen (N)", "氮 (N)", "Nitrogen (N)", "நைட்ரஜன் (N)"),
    "metric_phosphorus": ("Phosphorus (P)", "磷 (P)", "Fosforus (P)", "பாஸ்பரஸ் (P)"),
    "metric_potassium": ("Potassium (K)", "钾 (K)", "Kalium (K)", "பொட்டாசியம் (K)"),
    "metric_soil_ph": ("Soil pH", "土壤 pH", "pH tanah", "மண் pH"),
    "metric_water_ph": ("Water pH", "水 pH", "pH air", "நீர் pH"),
    "metric_water_ec": ("Water EC", "水电导率 (EC)", "EC air", "நீர் EC"),
    "metric_water_nitrate": ("Water nitrate", "水中硝酸盐", "Nitrat air", "நீர் நைட்ரேட்"),
    # The number must come first: Streamlit colours the arrow by the leading +/- sign.
    "below_target": ("{v} {unit} below target", "{v} {unit}（低于目标）", "{v} {unit} di bawah sasaran",
                     "{v} {unit} இலக்கை விடக் குறைவு"),
    "above_target": ("{v} {unit} above target", "{v} {unit}（高于目标）", "{v} {unit} melebihi sasaran",
                     "{v} {unit} இலக்கை விட அதிகம்"),
    "target_range": ("Target {low}-{high} {unit}", "目标范围 {low}-{high} {unit}",
                     "Sasaran {low}-{high} {unit}", "இலக்கு {low}-{high} {unit}"),
    "status_low": ("low", "偏低", "rendah", "குறைவு"),
    "status_high": ("high", "偏高", "tinggi", "அதிகம்"),
    "out_of_range_item": ("{zone}: {label} is {status} ({value}, target {low}-{high})",
                          "{zone}：{label}{status}（{value}，目标 {low}-{high}）",
                          "{zone}: {label} {status} ({value}, sasaran {low}-{high})",
                          "{zone}: {label} {status} ({value}, இலக்கு {low}-{high})"),
    "out_of_range": ("Out of range:", "超出范围：", "Di luar julat:", "வரம்பிற்கு வெளியே:"),
    "all_in_range": ("All readings are in range.", "所有读数均在范围内。", "Semua bacaan dalam julat.",
                     "எல்லா அளவீடுகளும் வரம்பிற்குள் உள்ளன."),
    "history_48h": ("History (last 48 hours)", "历史记录（最近 48 小时）", "Sejarah (48 jam lalu)",
                    "வரலாறு (கடந்த 48 மணிநேரம்)"),
    "metric": ("Metric", "指标", "Metrik", "அளவீடு"),
    "get_sensor_advice": ("Get sensor advice", "获取传感器建议", "Dapatkan nasihat sensor",
                          "உணரி ஆலோசனையைப் பெறு"),
}

# Weather descriptions from weather.WMO: English -> (Chinese, Malay, Tamil)
WEATHER: dict[str, tuple[str, str, str]] = {
    "Clear": ("晴", "Cerah", "தெளிவு"),
    "Mostly clear": ("大致晴朗", "Kebanyakannya cerah", "பெரும்பாலும் தெளிவு"),
    "Partly cloudy": ("局部多云", "Sebahagian berawan", "பகுதி மேகமூட்டம்"),
    "Overcast": ("阴天", "Mendung", "மேகமூட்டம்"),
    "Fog": ("雾", "Kabus", "மூடுபனி"),
    "Rime fog": ("雾凇", "Kabus beku", "உறைபனி மூடுபனி"),
    "Light drizzle": ("小毛毛雨", "Gerimis ringan", "லேசான தூறல்"),
    "Drizzle": ("毛毛雨", "Gerimis", "தூறல்"),
    "Heavy drizzle": ("大毛毛雨", "Gerimis lebat", "கனத்த தூறல்"),
    "Light rain": ("小雨", "Hujan renyai", "லேசான மழை"),
    "Rain": ("雨", "Hujan", "மழை"),
    "Heavy rain": ("大雨", "Hujan lebat", "கனமழை"),
    "Light snow": ("小雪", "Salji ringan", "லேசான பனிப்பொழிவு"),
    "Snow": ("雪", "Salji", "பனிப்பொழிவு"),
    "Heavy snow": ("大雪", "Salji lebat", "கடும் பனிப்பொழிவு"),
    "Rain showers": ("阵雨", "Hujan sekejap-sekejap", "விட்டு விட்டு மழை"),
    "Heavy showers": ("强阵雨", "Hujan lebat sekejap-sekejap", "கனத்த விட்டு விட்டு மழை"),
    "Violent showers": ("暴雨", "Hujan ribut", "மிகக் கனத்த மழை"),
    "Thunderstorm": ("雷暴", "Ribut petir", "இடியுடன் கூடிய மழை"),
    "Thunderstorm, hail": ("雷暴伴冰雹", "Ribut petir dengan hujan batu", "ஆலங்கட்டியுடன் இடிமழை"),
    "Thunderstorm, heavy hail": ("雷暴伴大冰雹", "Ribut petir dengan hujan batu lebat",
                                 "கடும் ஆலங்கட்டியுடன் இடிமழை"),
}


def has(key: str) -> bool:
    return key in STRINGS


def tr(lang: str, key: str, **kwargs) -> str:
    """Translate a key. Falls back to English, then to the key itself."""
    entry = STRINGS.get(key)
    if entry is None:
        return key
    idx = _ORDER.index(lang) if lang in _ORDER else 0
    text = entry[idx] or entry[0]
    try:
        return text.format(**kwargs) if kwargs else text
    except (KeyError, IndexError):
        return entry[0].format(**kwargs)


def weather_condition(lang: str, english: str) -> str:
    if lang == "en" or english not in WEATHER:
        return english
    return WEATHER[english][_ORDER.index(lang) - 1]


_EN_WORDS = {"the", "and", "with", "water", "soil", "leaves", "plant", "plants", "for", "to",
             "of", "is", "are", "when", "every", "if", "it", "your", "this", "or", "in"}
_MS_WORDS = {"dan", "yang", "untuk", "dengan", "air", "tanah", "daun", "tanaman", "setiap",
             "jika", "pada", "ini", "anda", "atau", "di", "ke", "tidak", "boleh", "supaya"}


def looks_untranslated(text: str, lang: str) -> bool:
    """Rough check that AI text is still in English when another language was chosen."""
    if lang == "en" or not text.strip():
        return False
    if lang in ("zh", "ta"):
        letters = [c for c in text if c.isalpha()]
        return bool(letters) and sum(c.isascii() for c in letters) / len(letters) > 0.6
    words = re.findall(r"[a-z]+", text.lower())
    return sum(w in _EN_WORDS for w in words) > sum(w in _MS_WORDS for w in words)
