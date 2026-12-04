# AgroScan AI — Smart Farming, Healthy Crops

**AgroScan AI** is a bilingual (**English & Kannada / ಕನ್ನಡ**) plant disease screening and farmer decision-support application built with **Streamlit + PyTorch** (`streamlit_app.py`), alongside a complementary **React + Node.js** web interface (`src/` and `server/`).

## Key Features

- **AgroScan AI Leaf Disease Scanner (`agroscan_ml.py`, `streamlit_app.py`)**: Real leaf screening using a local trained **PyTorch ResNet-34** PlantVillage model (`models/best_resnet34_plantdisease.pth`, 39 classes across 14 crops plus background/blurry-image checks) with zero invented certainty.
- **Treatment and Find Nearby (`farm_supplies.py`, `streamlit_app.py`)**: Guided post-scan workflow requiring confirmed crop & Karnataka location, showing only verified Indian **PPQS / CIB&RC** active ingredients, label-approved crop/target, Pre-Harvest Interval (PHI), **ICAR** protective gear (PPE) & cultural IPM tips, or `"No verified pesticide recommendation available"` when missing/unverified — strictly separated from nearby shop listings.
- **AgroTraffic (`agrotraffic.py`)**: Three-colour visual plant health indicator (Green / Yellow / Red) directly driven by verified model output and visual analysis.
- **AgroSignal AI (`agrosignal.py`)**: Visual plant stress fingerprint extraction stored in local SQLite (`data/agrosignal_history.db`, auto-created at runtime) for tracking leaf recovery across dates, plus optional labeled simulated demo records.
- **AgroInvisible (`agroinvisible.py`)**: Before-and-after leaf image comparison with subtle stress heatmaps.
- **Live Karnataka Weather & Field Check-In (`weather_checkin.py`)**: Live headquarters weather and short forecasts for all **31 Karnataka districts** using Open-Meteo geocoding & forecast APIs, plus mobile-friendly TTS audio readout and field monitoring notes.
- **Find Farm Supplies Nearby (`farm_supplies.py`)**: Search real agricultural input shops across Karnataka via OpenStreetMap Nominatim, with connected-only inventory checks (`Call to confirm` when live partner stock is unavailable or stale) and PPQS/CIB&RC banned/restricted product verification.
- **AgroGuide AI & Voice Assistant (`agroguide.py`, `voice_assistant.py`)**: Scan-aware bilingual assistant grounded in Kaggle crop-disease guidance and optional OpenAI / Gemini cloud synthesis, plus Kannada/English voice playback.

---

## Prerequisites

- **Python 3.13** (recommended) with `pip`
- **Node.js 20+** (optional, only if running the companion Vite + Express full-stack interface or downloading Kaggle assets via `npm` scripts)
- Trained model weights at `models/best_resnet34_plantdisease.pth` and optional Kaggle reference CSVs in `data/kaggle/` (gitignored; see setup below)

---

## Running the AgroScan AI Streamlit App (Primary UI)

### 1. Install Python Dependencies
```powershell
pip install -r requirements.txt
```
*(If multiple Python versions are installed on Windows, use `py -3.13 -m pip install -r requirements.txt`.)*

### 2. Configure Environment Variables (`.env`)
Copy `.env.example` to `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

*(macOS / Linux / Git Bash: `cp .env.example .env`)*

Most core features run **without any API key**:
- Local PyTorch ResNet-34 leaf disease detection
- Weather & Field Check-In for all 31 Karnataka districts (Open-Meteo)
- Nearby agricultural input shop lookup (OpenStreetMap Nominatim + offline PPQS/CIB&RC catalog)
- AgroSignal SQLite plant history

#### Environment Variables Reference (`.env`)

| Variable | Required? | Default / Example | Purpose |
| :--- | :--- | :--- | :--- |
| `AI_PROVIDER` | Optional | `auto` | AI routing (`auto`, `local-kaggle-ml`, `openai`, or `gemini`) |
| `AI_MODEL` | Optional | `gpt-4o-mini` | Cloud model override (`gpt-4o-mini` for OpenAI, `gemini-2.5-flash` for Gemini) |
| `OPENAI_API_KEY` | Optional | *(empty)* | Enables OpenAI cloud vision & AgroGuide LLM responses |
| `OPENAI_BASE_URL` | Optional | `https://api.openai.com/v1` | Custom OpenAI-compatible endpoint URL |
| `GEMINI_API_KEY` | Optional | *(empty)* | Enables Google Gemini vision & AgroGuide LLM responses |
| `KAGGLE_API_TOKEN` | Optional | *(empty)* | Downloads Kaggle PlantVillage evaluation data & crop reference CSVs (`npm run sync:kaggle`) |
| `GOOGLE_PLACES_API_KEY` | Optional | *(empty)* | Optional server-side Google Places supplement for Farm Supplies shop search |
| `SENSOR_INGEST_TOKEN` | Optional | *(empty)* | Token authenticating real IoT field telemetry writes in `sensor_monitor.py` |
| `SENSOR_HARDWARE_MODEL` | Optional | *(empty)* | Connected hardware label for live sensor telemetry |
| `PORT` | Optional | `3001` | Node backend API port (for the companion Node/React stack) |
| `ALLOW_DEMO_FALLBACK` | Optional | `false` | Enables explicit dev UI demo fallback when `true` (keep `false` in production) |
| `VITE_ENABLE_DEMO_FALLBACK` | Optional | `false` | Frontend companion flag for dev demo fallback |

> **Security Note:** Never commit `.env`, `.streamlit/secrets.toml`, API keys, SQLite databases (`*.db`), or private farmer uploads (`data/field_checkins/`). These paths are excluded via `.gitignore`.

### 3. Download Local Kaggle Datasets & Model Weights (First-Time Setup)
If `models/best_resnet34_plantdisease.pth` and `data/kaggle/raw/` are not already present on disk, set `KAGGLE_API_TOKEN` in `.env` and run:
```powershell
npm.cmd install
npm.cmd run sync:kaggle
npm.cmd run sync:kaggle-model
```

### 4. Start the Streamlit Application
```powershell
streamlit run streamlit_app.py --server.address localhost --server.port 8501 --server.headless true
```
Or simply:
```powershell
streamlit run streamlit_app.py
```
Then open **http://localhost:8501** in your browser.

---

## Companion React + Node.js Stack (Optional)

If you also want to run or develop the React + Vite frontend (`:5173`) and Node.js API server (`:3001`):

```powershell
npm.cmd install
npm.cmd run dev
```

For production build & start:
```powershell
npm.cmd run build
npm.cmd start
```

---

## Verification & Automated Tests

Run the Python & Streamlit test suite:
```powershell
python -m unittest tests/test_agroscan_streamlit.py -v
```

Run the Node.js & React utility tests:
```powershell
npm.cmd test
```
