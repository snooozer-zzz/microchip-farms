# Put Farm Assistant online for phones

After these steps the app has a web address (for example `https://microchip-farms.streamlit.app`)
that farmers open on their phone, log in with a password, and add to their home screen.

Hosting is free on **Streamlit Community Cloud**. Growth records and feedback are kept in a free
**Supabase** database, because the hosting wipes its own files whenever the app restarts.

Total time: about 30 minutes.

> **Who must do this:** Streamlit only deploys from a GitHub repository where you are an **admin**.
> For `snooozer-zzz/microchip-farms`, the **snooozer-zzz** account must do Part 2, or make another
> teammate an admin (GitHub repository → **Settings → Collaborators** → change role to **Admin**).

---

## Part 1: Create the online database (Supabase)

1. Go to <https://supabase.com> and click **Start your project**. Sign up (signing in with
   GitHub is easiest).
2. Click **New project**.
   - **Name:** `farm-assistant`
   - **Database password:** click **Generate a password**, then **copy it and keep it safe**.
     If you type your own, use only letters and numbers, because symbols such as `@` or `#`
     break the connection address.
   - **Region:** **Southeast Asia (Singapore)**.
   - Click **Create new project** and wait 1 to 2 minutes.
3. At the top of the project page, click **Connect**.
4. Under **Connection string**, choose **URI**, and under method choose **Session pooler**.
   (Do not use "Direct connection": Streamlit's servers cannot reach it.)
5. Copy the address. It looks like this:
   ```
   postgresql://postgres.abcdefghij:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres
   ```
6. Replace `[YOUR-PASSWORD]` (including the square brackets) with the database password from
   step 2. This full address is your **DATABASE_URL**. Keep it private.

The app creates its own tables the first time it runs. You do not need to make any.

> The free Supabase plan pauses a project after a week without use. If the app says it
> cannot connect, open the project on supabase.com and click **Restore project**.

---

## Part 2: Put the app online (Streamlit Community Cloud)

1. Go to <https://share.streamlit.io> and click **Continue with GitHub**. Sign in as the
   repository admin (see the note at the top) and allow access.
2. Click **Create app**, then **Deploy a public app from GitHub** (or "Yup, I have an app").
3. Fill in:
   - **Repository:** `snooozer-zzz/microchip-farms`
   - **Branch:** `farmer-features` (use `main` once the pull request is merged)
   - **Main file path:** `app.py`
   - **App URL:** choose a name, for example `microchip-farms`
4. Click **Advanced settings**.
   - **Python version:** **3.12**
   - **Secrets:** paste the block below, replacing every value with your own:
     ```toml
     APP_PASSWORD = "choose-a-password-for-farmers"

     GROQ_API_KEY = "gsk_..."
     GEMINI_API_KEY = "AIza..."
     GROQ_VISION_MODEL = "qwen/qwen3.8-27b"
     GROQ_TEXT_MODEL = "openai/gpt-oss-120b"
     GEMINI_MODEL = "gemini-3.1-flash-lite"

     DATABASE_URL = "postgresql://postgres.abcdefghij:YOURPASSWORD@aws-0-ap-southeast-1.pooler.supabase.com:5432/postgres"
     DEFAULT_LOCATION = "Singapore"
     ```
     - Every value needs **double quotes** around it.
     - Copy the keys and model names from your own `.env` file. The model names above are the
       ones that worked in December 2026. Run `python check_models.py` on your computer if
       you are not sure.
     - Use a password that is hard to guess (at least 10 characters, not a word).
   - Click **Save**.
5. Click **Deploy**. The first start takes 2 to 5 minutes while it installs the packages.
6. When the login screen appears, enter the password. Check that the sidebar shows ✅ for
   Groq and Gemini, and that there is **no** yellow warning about the online database.

To change a key, the password or a model later: open <https://share.streamlit.io>, click
**⋮** next to the app → **Settings → Secrets**, edit, and **Save**. The app restarts by itself.

When you push new code to the branch on GitHub, the online app updates by itself within a
minute or two.

---

## Part 3: Install it on a phone

Send farmers the app address and the password (in person or by private message, not in a
public group).

**Android (Chrome):**
1. Open the app address in **Chrome** and log in.
2. Tap **⋮** (top right) → **Add to Home screen** → **Add**.

**iPhone (Safari):**
1. Open the app address in **Safari** and log in.
2. Tap the **Share** button (square with an arrow) → **Add to Home Screen** → **Add**.

The Farm Assistant icon now opens the app like a normal app.

**Tips for phone users:**
- Tap **»** at the top left to open the menu with the language and farm location.
- For plant photos, choose **Upload photo**. The phone then offers the **back camera**, which
  takes better plant photos than "Take photo".
- Allow the camera when the browser asks.

---

## Good to know

- **Sleeping app:** if nobody uses the app for a while, Streamlit puts it to sleep. The next
  visitor sees a "wake up" button; it takes about 30 seconds to start again.
- **Shared data:** everyone who logs in sees the same growth records and feedback. Use clear
  plant names, for example "Ali - Tomato bed 1".
- **Internet needed:** the app does not work offline.
- **Changing the password:** edit `APP_PASSWORD` in the secrets (Part 2). People who are already
  logged in stay logged in until they close the app or tap **Log out**.
- **Costs:** Streamlit Community Cloud and the Supabase free plan cost nothing. The AI keys use
  your Groq and Gemini free limits, so everyone using the app shares those limits.
- **Running on your computer** still works as before (see `SETUP.md`). Without `APP_PASSWORD`
  in `.env` there is no login, and without `DATABASE_URL` records are saved in the `data` folder.

## If something goes wrong

| What you see | What to do |
|---|---|
| "You do not have admin access" when deploying | Deploy from the **snooozer-zzz** account, or have them make you an admin (note at the top). |
| Error page mentioning `psycopg`, `connection` or `timeout` | Check `DATABASE_URL` in the secrets: it must be the **Session pooler** address with your real password and no square brackets. Also check the Supabase project is not paused. |
| `password authentication failed` | The database password inside `DATABASE_URL` is wrong. In Supabase: **Project Settings → Database → Reset database password**, then update the secret. |
| Yellow warning "No online database is set up" | `DATABASE_URL` is missing from the secrets. Records will be lost on restart until you add it. |
| ❌ next to Groq or Gemini | The key is missing or not in quotes in the secrets. |
| "The AI could not answer" with `404` | A model was retired. Run `python check_models.py` on your computer and copy the new model names into the secrets. |
| Camera does not open | Allow camera access for the site in the phone's browser settings, or use **Upload photo**. |
| Read-aloud does not start by itself | Phones often block sound that starts by itself. Tap ▶ on the audio player. |
