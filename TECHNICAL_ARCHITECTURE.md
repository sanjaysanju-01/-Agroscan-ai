# PlantCare AI — Technical Architecture & Workflow

This document explains the technical stack, module structure, API design, ML inference pipeline, voice assistant flow, and bilingual (English / Kannada) architecture of **PlantCare AI**.

---

## 1. Tech Stack

| Layer | Technology / Modules | Purpose |
| :--- | :--- | :--- |
| **Frontend UI** | React 19, Vite 6, `lucide-react`, CSS3 (`src/styles/tokens.css`, `src/styles/global.css`) | Responsive UI, live camera/upload scanner, results, voice assistant, English/Kannada i18n |
| **Typography** | `Fraunces`, `Plus Jakarta Sans`, `Noto Sans Kannada` (`index.html`) | Editorial display headings, readable UI text, and full Kannada Unicode support |
| **Backend Server** | Node.js `node:http` (`server/index.js`) | Exposes `/api/*` endpoints (proxied from Vite `:5173` to `:3001` in dev) and serves `dist/` in production |
| **Local Vision ML** | Python 3.13, PyTorch `2.15.0+cpu`, `torchvision`, `Pillow`, `NumPy` (`ml/predict_leaf.py`, `ml/inference_worker.py`) | 39-class ResNet-34 PlantVillage classifier (`models/best_resnet34_plantdisease.pth`) |
| **Cloud AI (Optional)** | OpenAI Vision/Chat API & Google Gemini API (`server/aiClient.js`) | Optional multimodal cloud provider when `OPENAI_API_KEY` or `GEMINI_API_KEY` is configured |
| **Kaggle Grounding** | Kaggle REST API v1 (`server/kaggleClient.js`, `server/knowledgeBase.js`) | Downloads & indexes 73 crop-disease profiles across 37 crops and 39 PlantVillage classes |
| **Voice I/O** | Web Speech API (`SpeechRecognition` + `speechSynthesis`, `src/utils/voiceSupport.js`) | Bilingual (`en-US` / `kn-IN`) voice-to-text input and spoken TTS playback |
| **Testing** | Node built-in `node:test` (`tests/plantcare.test.js`, `tests/server.test.js`) | Unit tests and in-memory HTTP handler verification (18 tests) |

---

## 2. Project Directory Structure

```text
├── index.html
├── package.json
├── vite.config.js
├── .env.example
├── .gitignore
├── README.md
├── TECHNICAL_ARCHITECTURE.md
├── public/
│   └── images/
│       ├── hero-plant.jpg
│       ├── sample-early-blight.jpg
│       ├── sample-powdery-mildew.jpg
│       └── sample-healthy-leaf.jpg
├── scripts/
│   ├── dev.js                         # Runs backend API (:3001) + Vite dev server (:5173)
│   ├── syncKaggleDatasets.js          # Downloads Kaggle CSV/JSON plant-disease datasets
│   └── downloadKaggleModelAndEval.js  # Downloads ResNet-34 weights & PlantVillage eval images
├── ml/
│   ├── predict_leaf.py                # 3-view ResNet-34 inference + sharpness & background checks
│   ├── inference_worker.py            # Persistent warm stdin/stdout JSON-lines inference worker
│   ├── evaluate_kaggle_model.py       # Evaluates ResNet-34 on Kaggle PlantVillage images
│   └── train_kaggle_model.py          # Optional ResNet-18 transfer-learning training script
├── server/
│   ├── index.js                       # HTTP router (/api/health, /api/knowledge, /api/analyze-plant, /api/assistant)
│   ├── env.js                         # Root .env loader & AI_PROVIDER=auto resolution
│   ├── validation.js                  # Server-side MIME, 10 MB size & magic-byte validation
│   ├── kaggleClient.js                # Official Kaggle API v1 dataset file downloader
│   ├── knowledgeBase.js               # CSV/JSON compiler, search index & AI prompt/result grounding
│   ├── localMlClient.js               # Node <-> Python worker bridge & treatment guidance builder
│   ├── aiClient.js                    # OpenAI & Google Gemini vision client + JSON normalizer
│   ├── plantPrompt.js                 # Cautious, no-guessing system & user prompt builder
│   ├── assistantClient.js             # Voice/text Q&A responder (local grounded + cloud LLM)
│   └── kannadaLocalization.js         # Kannada crop/disease labels & safety/reminder strings
├── src/
│   ├── App.jsx
│   ├── main.jsx
│   ├── i18n/
│   │   ├── LanguageContext.jsx        # React Context + localStorage ('plantcare_language') persistence
│   │   └── translations.js            # Complete English ('en') & Kannada ('kn') UI dictionary
│   ├── data/
│   │   ├── demoResults.js             # Optional dev-only demo fallback profiles
│   │   └── learnContent.js            # Prevention habits & common leaf issue reference data
│   ├── utils/
│   │   ├── apiClient.js               # Frontend HTTP client for /api/*
│   │   ├── cameraSupport.js           # MediaDevices capability & error mapper
│   │   ├── fileValidation.js          # Client-side JPG/PNG/WEBP & 10 MB validator
│   │   ├── treatmentGuidance.js       # Contextual plant-type & location guidance builder
│   │   └── voiceSupport.js            # SpeechRecognition & SpeechSynthesis locale/error helpers
│   └── components/
│       ├── Navbar.jsx / .css
│       ├── Hero.jsx / .css
│       ├── PlantScanner.jsx / .css
│       ├── ResultsSection.jsx / .css
│       ├── VoiceAssistant.jsx / .css
│       ├── HowItWorks.jsx / .css
│       ├── LearnSection.jsx / .css
│       └── Footer.jsx / .css
└── tests/
    ├── plantcare.test.js
    └── server.test.js
```

---

## 3. System Architecture Diagram

```mermaid
flowchart LR
    U["Browser UI (React + Vite :5173)"] -->|"Camera / Upload / Voice / Lang"| API["Vite Proxy (/api/* -> :3001)"]
    API --> S["Node.js HTTP Server (server/index.js)"]
    S -->|"MIME, 10MB & Magic Bytes"| V["server/validation.js"]
    S -->|"AI_PROVIDER=auto -> local-kaggle-ml"| PY["Warm Python Worker (ml/inference_worker.py)"]
    PY -->|"3-View ResNet-34 + Sharpness"| PTH["best_resnet34_plantdisease.pth"]
    S -->|"Optional Cloud LLM"| CLOUD["OpenAI / Gemini API (.env keys)"]
    S -->|"Ground & Enrich"| KB["Kaggle Knowledge Base (73 diseases, 39 classes)"]
    S -->|"POST /api/assistant"| AST["Assistant Engine (server/assistantClient.js)"]
    KB --> AST
```

---

## 4. Server Configuration & Security (`server/env.js`)

- **`loadDotEnv()`**: Automatically resolves `.env` from the project root, strips Windows UTF-8 BOM (`\uFEFF`) and optional `export ` prefixes, and ignores unedited placeholders (e.g., `your_openai_api_key_here`).
- **Secret Isolation**: `KAGGLE_API_TOKEN`, `OPENAI_API_KEY`, and `GEMINI_API_KEY` remain strictly on the server. Neither `src/` nor `dist/` receives any secret; `GET /api/health` returns only `{ ok, configured, provider, model, allowDemoFallback, kaggle }`.
- **Provider Resolution (`AI_PROVIDER=auto`)**:
  1. Uses `openai` if `OPENAI_API_KEY` is configured.
  2. Else uses `gemini` if `GEMINI_API_KEY` is configured.
  3. Else automatically activates `local-kaggle-ml` if `models/best_resnet34_plantdisease.pth` is present.

---

## 5. Backend API Endpoints (`server/index.js`)

1. **`GET /api/health`**
   - Reports active provider, model metadata, and synced Kaggle knowledge base statistics.
2. **`GET /api/knowledge?q=<query>`**
   - Searches the compiled Kaggle CSV/JSON disease library and returns matching records for the searchable library in `LearnSection.jsx`.
3. **`POST /api/analyze-plant`**
   - Request JSON: `{ imageDataUrl, mimeType, fileName, plantType, location, language }`.
   - Validates `image/jpeg`, `image/png`, `image/webp`, decoded size `<= 10 MB`, and file magic bytes (`server/validation.js`).
   - Runs either `analyzePlantWithLocalModel` (`local-kaggle-ml`) or `analyzePlantWithAI` (`openai` / `gemini`), normalizes the JSON shape, attaches `kaggleGrounding` metadata, and localizes all output into English or Kannada.
4. **`POST /api/assistant`**
   - Request JSON: `{ question, history, scanContext, language }`.
   - Validates question length (`1–1000` chars) and produces cautious, spoken-friendly answers grounded in `scanContext` (if a scan exists) and the Kaggle Knowledge Base.

---

## 6. End-to-End Feature Workflows

### A. Plant Scanner & ML Inference Workflow
1. **Image Acquisition (`PlantScanner.jsx`)**:
   - **Live Camera**: Requests `navigator.mediaDevices.getUserMedia` only after the user taps **“Open camera”**, renders a leaf guide frame, captures a `<canvas>` JPEG `Blob`, and stops media tracks on capture/close.
   - **Upload / Samples**: Accepts drag-and-drop or file picker (`JPG`, `PNG`, `WEBP` up to `10 MB`) or one of three sample leaves.
2. **Submission (`apiClient.js`)**:
   - Converts the `File`/`Blob` to a base64 Data URL and sends `POST /api/analyze-plant` with the selected `language`.
3. **Local ResNet-34 Inference (`localMlClient.js` -> `ml/inference_worker.py` -> `ml/predict_leaf.py`)**:
   - Node spawns a persistent Python 3.13 worker communicating via JSON lines over stdin/stdout so ResNet-34 loads once.
   - Evaluates 3 views (full `224×224`, center `78%` zoom crop, and mirrored center crop) with `[0.30, 0.40, 0.30]` weighting, plus a Laplacian sharpness score and `Background_without_leaves` check.
   - Evaluates `models/best_resnet34_plantdisease.pth` (verified at `100.0%` Top-1/Top-3 on 28 PlantVillage images across 7 classes in `models/model_metadata.json`).
4. **Structured Results (`ResultsSection.jsx`)**:
   - Displays `"Possible diagnosis"`, confidence estimate, visible signs, immediate containment steps, low-risk care options, product active-ingredient categories (never inventing dosages or guaranteeing cures), safety guidance (people, pets, pollinators, edible crops), prevention steps, interactive plant-type/location tailoring (`treatmentGuidance.js`), and matched Kaggle reference details.

### B. Voice Assistant Workflow (`VoiceAssistant.jsx`)
1. **Voice Capture**: Requests microphone/speech recognition only when the user taps **“Talk to PlantCare”**, setting `SpeechRecognition.lang` to `en-US` or `kn-IN` with `interimResults = true`.
2. **Review & Edit**: Streams recognized speech into an editable `<textarea>` so users can inspect or edit words before submitting. Falls back cleanly to typed input when speech recognition is unsupported or permission is denied.
3. **Context-Aware Reply**: Sends `POST /api/assistant` with `scanContext` (or explicitly states no image has been analyzed when `scanContext` is null).
4. **Text-to-Speech Playback**: Speaks responses via `window.speechSynthesis` with **Replay**, **Pause / Resume**, and **Stop** controls, checking Kannada voice availability (`hasSpeechSynthesisVoiceForLanguage`) and falling back cleanly to on-screen text when no Kannada TTS voice is installed.

### C. Bilingual English & Kannada Workflow
1. **Language State (`LanguageContext.jsx`)**: Header toggle (`English` / `ಕನ್ನಡ`) updates React Context, saves `plantcare_language` in `localStorage`, and sets `<html lang="en|kn">`.
2. **Full-Stack Sync**: Swaps all UI labels via `src/i18n/translations.js`, updates speech locales (`en-US` / `kn-IN`), and forwards `language` to `/api/analyze-plant` and `/api/assistant` so scan results and assistant answers match the chosen language.

---

## 7. Operational Commands

```powershell
# Run all 18 unit & HTTP handler tests
npm.cmd test

# Build production frontend bundle into dist/
npm.cmd run build

# Run full-stack development servers (API :3001 + Vite :5173)
npm.cmd run dev

# Sync Kaggle tabular datasets / ResNet-34 weights & eval set
npm.cmd run sync:kaggle
npm.cmd run sync:kaggle-model
npm.cmd run eval:kaggle
```
