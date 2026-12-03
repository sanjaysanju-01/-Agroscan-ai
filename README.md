# PlantCare AI

A responsive full-stack web application for **PlantCare AI**, centered around a **Scan a Plant** camera and photo scanner that sends leaf photos through a secure backend API to a configurable vision-capable AI service (`OpenAI Vision` by default, or `Google Gemini Vision`) and displays honest, beginner-friendly screening and care guidance.

## Architecture Overview

- **Frontend (`src/`)**: React + Vite responsive UI with live camera capture (`getUserMedia` requested only when the user taps **“Open camera”**), leaf positioning guide, drag-and-drop/file upload (`JPG`, `PNG`, `WEBP` up to `10 MB`), loading/retry/error states, and structured treatment & safety cards. The frontend calls `/api/health` and `/api/analyze-plant` and **never** receives or stores API keys.
- **Backend API (`server/`)**: Node.js HTTP server (`server/index.js`) that loads `.env` from the project root via `server/env.js` and exposes:
  - `GET /api/health` — reports whether an AI provider is configured (without exposing secrets).
  - `POST /api/analyze-plant` — validates uploaded/captured image MIME type, size, and magic bytes, then calls the configured AI vision provider.

## Vision Providers & Local Kaggle ML Model

PlantCare AI supports **two ways** to run real plant disease screening (`AI_PROVIDER=auto` by default):

1. **Local Kaggle-Trained ResNet-34 Model (`local-kaggle-ml`, active automatically when no cloud API key is set):**
   - Uses `KAGGLE_API_TOKEN` in `.env` to download the PlantVillage ResNet-34 checkpoint (`39` classes across `14` crops + background detection) and PlantVillage validation images (`npm run sync:kaggle-model`), plus curated Kaggle crop-disease symptom & control datasets (`npm run sync:kaggle`).
   - Runs locally on Python 3.13 + PyTorch with **no OpenAI or Gemini API key required**.
2. **Cloud Vision AI (`openai` or `gemini`, optional):**
   - Set `OPENAI_API_KEY` (or `GEMINI_API_KEY`) in `.env` if you want to use a cloud multimodal LLM instead.

### 1. Install dependencies
```bash
npm install
```
*(On Windows PowerShell if script execution policy blocks `npm.ps1`, use `npm.cmd` instead of `npm`.)*

### 2. Optional: Get an OpenAI API key (only needed if using cloud `openai` mode)
1. Sign in (or create an account) at [OpenAI Platform](https://platform.openai.com/api-keys).
2. Open **API keys** and click **Create new secret key**.
3. Copy the generated key (`sk-...`) — OpenAI only shows it once.
4. Make sure your OpenAI Platform account has active billing/API credits (a ChatGPT Plus subscription is separate from OpenAI API usage).

### 3. Create `.env` in the project root
Create a file named `.env` in the root folder (`d:\ai plant disease detection\.env`) by copying `.env.example`:

- **Windows PowerShell:**
  ```powershell
  Copy-Item .env.example .env
  ```
- **macOS / Linux / Git Bash:**
  ```bash
  cp .env.example .env
  ```

### 4. Add your AI API key to `.env`
Open `.env` in the project root and paste your OpenAI key after `OPENAI_API_KEY=`:

```env
PORT=3001
AI_PROVIDER=openai
AI_MODEL=gpt-4o-mini
OPENAI_API_KEY=sk-proj-your-real-key-here
```

*(Alternative: if you prefer Google Gemini instead of OpenAI, set `AI_PROVIDER=gemini`, `AI_MODEL=gemini-2.5-flash`, and set `GEMINI_API_KEY=your-real-gemini-key` in `.env`.)*

### 5. Start or restart the app so it picks up `.env`
The Node.js server reads `.env` once at startup, so if the app is already running:
1. Stop the running server in the terminal with **`Ctrl + C`**.
2. Start both the backend API server (`:3001`) and the Vite frontend (`:5173`) again:
   ```powershell
   npm.cmd run dev
   ```
   *(Or `npm run dev` in Command Prompt / macOS / Linux.)*
3. Open **http://localhost:5173/** — the banner at the top of **Scan a Plant** will switch to **“AI Vision Ready”**.

> **Optional Development Demo Fallback:** Real AI results are only shown after a successful API response. If you want an explicit, clearly labeled `"Preview demo result (dev fallback)"` button while developing UI without an API key, set `ALLOW_DEMO_FALLBACK=true` and `VITE_ENABLE_DEMO_FALLBACK=true` in `.env` (off in production by default).

### 6. Sync Kaggle plant disease datasets (optional / recommended)
If you set `KAGGLE_API_TOKEN` in `.env`, run:
```bash
npm run sync:kaggle
```
This downloads curated Kaggle plant disease symptom, control, and PlantVillage taxonomy datasets into `data/kaggle/raw/` so the AI vision prompt and results screen can cross-check predictions and power the searchable Kaggle disease library in the **Learn** section.

*(Note: Kaggle provides datasets rather than a live image-inference API, so `OPENAI_API_KEY` or `GEMINI_API_KEY` is still required for real-time photo scanning.)*

### 7. Run tests and production server
```bash
npm test
npm run build
npm start
```
In production (`npm start`), `server/index.js` loads `.env` from the project root and serves both `/api/*` and the built `dist/` frontend on `PORT` (default `3001`).
