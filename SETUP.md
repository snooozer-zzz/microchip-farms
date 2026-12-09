# How to run Farm Assistant in VS Code

A step-by-step guide for someone setting up the app for the first time.
The steps are written for **Windows**. Mac/Linux differences are noted in *italics*.

Setup takes about 15 minutes the first time and 1 minute after that.

---

## Part 1: Install the tools (only once per computer)

### Step 1: Install Python 3.12

1. Go to <https://www.python.org/downloads/> and download **Python 3.12** (or newer).
2. Run the installer.
3. **Important:** on the first screen, tick **"Add python.exe to PATH"**.
4. Click **Install Now**.

> Python 3.8 or older will **not** work. The app needs 3.10 or newer.

### Step 2: Install Git

1. Go to <https://git-scm.com/downloads> and download Git for your computer.
2. Run the installer and keep all the default options.

### Step 3: Install VS Code

1. Go to <https://code.visualstudio.com/> and install VS Code.
2. Open VS Code, click the **Extensions** icon on the left (four squares), search for
   **Python** (by Microsoft) and click **Install**.

### Step 4: Get the AI keys (free)

You need at least one key. Having both is best: Groq is used first and Gemini is the backup.

- **Groq:** sign in at <https://console.groq.com/keys>, click **Create API Key**, and copy it.
- **Gemini:** sign in at <https://aistudio.google.com/apikey>, click **Create API key**, and copy it.

Keep the keys private. Do not share them in screenshots, chats or GitHub.

---

## Part 2: Get the code (only once)

### Step 5: Download the project

1. Open VS Code.
2. Press `Ctrl+Shift+P` (*Mac: `Cmd+Shift+P`*), type **Git: Clone** and press Enter.
3. Paste this address and press Enter:
   ```
   https://github.com/snooozer-zzz/microchip-farms
   ```
4. Choose a folder to save it in (for example your Desktop).
5. When VS Code asks **"Would you like to open the cloned repository?"**, click **Open**.
6. If VS Code asks whether you trust the authors, click **Yes, I trust the authors**.

### Step 6: Open the terminal

In VS Code, click **Terminal → New Terminal** in the top menu. A terminal opens at the bottom.

Check that the terminal is in the project folder. The line should end with `microchip-farms>`:
```
PS C:\Users\you\Desktop\microchip-farms>
```
If it does not, type `cd` followed by the path to the folder, for example:
```powershell
cd C:\Users\you\Desktop\microchip-farms
```

> Type each command below **one at a time** and press Enter. Wait for it to finish before
> typing the next one.

### Step 7: Switch to the latest version of the app

The newest features are on the `farmer-features` branch until it is merged into `main`:
```powershell
git checkout farmer-features
```
It should say `Switched to a new branch 'farmer-features'`.
*(Skip this step once the pull request has been merged.)*

### Step 8: Create a Python environment

This makes a private folder (`.venv`) for the app's packages:
```powershell
py -3.12 -m venv .venv
```
*Mac/Linux: `python3 -m venv .venv`*

If you see `No runtime installed that matches 3.12`, Python 3.12 is not installed. Go back to Step 1.

### Step 9: Turn the environment on

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\activate
```
*Mac/Linux: `source .venv/bin/activate`*

The terminal line should now start with `(.venv)`. Check the Python version:
```powershell
python --version
```
It must say `Python 3.12.x` (or newer).

### Step 10: Install the app's packages

```powershell
pip install -r requirements.txt
```
This downloads Streamlit and the other packages. It takes 1 to 3 minutes. Wait until the
`(.venv) PS ...>` line comes back.

### Step 11: Add your AI keys

1. Create your settings file:
   ```powershell
   copy .env.example .env
   ```
   *Mac/Linux: `cp .env.example .env`*
2. In the VS Code file list on the left, click the new **`.env`** file (not `.env.example`).
3. Paste your keys after the `=` signs, with **no spaces**, like this:
   ```
   GROQ_API_KEY=gsk_abc123...
   GEMINI_API_KEY=AIza...
   DEFAULT_LOCATION=Singapore
   ```
   Change `DEFAULT_LOCATION` to the farm's town if it is not Singapore.
4. Save with `Ctrl+S`.

> Put keys only in `.env`. That file is never uploaded to GitHub. `.env.example` is uploaded,
> so never put real keys in it.

### Step 12: Choose the AI models

AI companies retire models often, so this script finds the ones that work with your keys:
```powershell
python check_models.py
```
It tests several models (this can take a few minutes) and then asks:
```
Write these lines into .env? [y/n]:
```
Type `y` and press Enter.

---

## Part 3: Run the app

### Step 13: Start it

```powershell
streamlit run app.py
```
- The first time, Streamlit may ask for an email address. Just press **Enter** to skip.
- Your web browser opens the app at <http://localhost:8501>. If it does not, open that
  address yourself.
- In the app's left sidebar, check there is a ✅ next to Groq and/or Gemini.

### Step 14: Stop it

Click in the VS Code terminal and press `Ctrl+C`.

---

## Every time after that

Open the `microchip-farms` folder in VS Code (**File → Open Folder**), open a new terminal,
and run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\activate
git pull
streamlit run app.py
```
*Mac/Linux: `source .venv/bin/activate`, then `git pull` and `streamlit run app.py`.*

If a teammate added new packages, also run `pip install -r requirements.txt` before
`streamlit run app.py`.

---

## Using the app

| Tab | What it does |
|---|---|
| 📷 Scan plant | Take or upload a photo. Shows the plant name, your photo next to an example photo, health, advice for the upcoming weather, and a care routine with a fun fact and companion plants. Tell the app if the identification was right. 🔊 reads the care routine aloud. |
| 📁 Batch scan | Check many photos at once and download a report. |
| 📏 Growth tracker | Add a plant, then record its height by hand or from a photo. Shows a growth chart. |
| 📋 Care routines | Type any plant name to get its care routine. |
| ⛅ Weather | 7-day forecast and farm warnings for the location in the sidebar. |
| 📡 Soil & water sensors | Nutrient and water levels (simulated for now). |

Change the language at the top of the sidebar: English, 中文, Bahasa Melayu or தமிழ்.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `streamlit : The term 'streamlit' is not recognized` | The environment is off, or the wrong one is on. Run `deactivate`, then `cd` into `microchip-farms` and do Step 9 again. The line must start with `(.venv)` and `python --version` must say 3.12. |
| `...Activate.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, then activate again. |
| `Could not open requirements file` or `Cannot find path ... .env.example` | The terminal is in the wrong folder. `cd` into `microchip-farms` (Step 6). |
| `fatal: not a git repository` | Same as above: `cd` into `microchip-farms`. |
| `No runtime installed that matches 3.12` | Install Python 3.12 (Step 1), then close and reopen VS Code. |
| ❌ next to Groq and Gemini in the sidebar | The keys are not in `.env`, or `.env` is in the wrong folder. It must be inside `microchip-farms`, next to `app.py`, and use `=` with no spaces. Restart the app after saving. |
| `The AI could not answer` with `404` or `model not found` | A model was retired. Run `python check_models.py` (Step 12) and restart the app. |
| `Read timed out` | The AI service was slow. Try again. If it keeps happening, run `python check_models.py`. |
| Weather tab shows `Could not load weather` | Check the farm location spelling in the sidebar and your internet connection. |
| `Read-aloud needs the gTTS package` | Run `pip install -r requirements.txt` and restart the app. |
| `ModuleNotFoundError: No module named ...` | Run `pip install -r requirements.txt` with the environment on. |
| The page shows an old version | Stop the app (`Ctrl+C`), run `git pull`, then `streamlit run app.py`. |
| Port 8501 is already in use | The app is already running in another terminal. Use that one, or close it with `Ctrl+C`. |

Your growth records and feedback are saved in the `data` folder inside `microchip-farms`.
They stay on your computer and are not uploaded to GitHub.
