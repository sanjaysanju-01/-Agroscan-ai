import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PROJECT_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PROJECT_ROOT_ENV = path.join(PROJECT_ROOT, '.env');
const LOCAL_MODEL_PATH = path.join(PROJECT_ROOT, 'models', 'best_resnet34_plantdisease.pth');
const LOCAL_META_PATH = path.join(PROJECT_ROOT, 'models', 'model_metadata.json');

function isPlaceholderSecret(value) {
  return /^your_[a-z0-9_]+_here$/i.test(value);
}

/**
 * Loads key=value pairs from a local .env file into process.env if not already defined.
 * Handles UTF-8 BOM, optional `export ` prefix, and quoted values.
 * @param {string} envFilePath
 */
export function loadDotEnv(envFilePath = PROJECT_ROOT_ENV) {
  if (!fs.existsSync(envFilePath)) return false;

  const content = fs.readFileSync(envFilePath, 'utf8').replace(/^\uFEFF/, '');
  for (const rawLine of content.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;

    const cleanLine = line.replace(/^export\s+/, '');
    const eqIndex = cleanLine.indexOf('=');
    if (eqIndex <= 0) continue;

    const key = cleanLine.slice(0, eqIndex).trim();
    let value = cleanLine.slice(eqIndex + 1).trim();

    if (
      (value.startsWith('"') && value.endsWith('"')) ||
      (value.startsWith("'") && value.endsWith("'"))
    ) {
      value = value.slice(1, -1);
    }

    if (!(key in process.env)) {
      process.env[key] = value;
    }
  }

  return true;
}

function readLocalModelInfo(modelPath = LOCAL_MODEL_PATH, metaPath = LOCAL_META_PATH) {
  if (!fs.existsSync(modelPath)) {
    return { ready: false, metadata: null };
  }
  let metadata = null;
  if (fs.existsSync(metaPath)) {
    try {
      metadata = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
    } catch {
      metadata = null;
    }
  }
  return { ready: true, metadata };
}

/**
 * Reads runtime server, AI provider, local ML model, and Kaggle configuration.
 * Secrets stay strictly on the server.
 * @param {Record<string, string | undefined>} env
 * @param {{ localModelReady?: boolean, localModelMetadata?: object | null }} [overrides]
 */
export function getServerConfig(env = process.env, overrides = {}) {
  const requestedProvider = (env.AI_PROVIDER || 'auto').trim().toLowerCase();
  const port = Number.parseInt(env.PORT || '3001', 10) || 3001;

  const rawOpenaiKey = (env.OPENAI_API_KEY || '').trim();
  const openaiApiKey = isPlaceholderSecret(rawOpenaiKey) ? '' : rawOpenaiKey;
  const openaiBaseUrl = (env.OPENAI_BASE_URL || 'https://api.openai.com/v1').trim().replace(/\/+$/, '');

  const rawGeminiKey = (env.GEMINI_API_KEY || '').trim();
  const geminiApiKey = isPlaceholderSecret(rawGeminiKey) ? '' : rawGeminiKey;

  const rawKaggleToken = (env.KAGGLE_API_TOKEN || '').trim();
  const kaggleApiToken = isPlaceholderSecret(rawKaggleToken) ? '' : rawKaggleToken;

  const localInfo =
    typeof overrides.localModelReady === 'boolean'
      ? { ready: overrides.localModelReady, metadata: overrides.localModelMetadata || null }
      : readLocalModelInfo();

  let provider = requestedProvider;
  if (provider === 'auto') {
    if (openaiApiKey) {
      provider = 'openai';
    } else if (geminiApiKey) {
      provider = 'gemini';
    } else if (localInfo.ready) {
      provider = 'local-kaggle-ml';
    } else {
      provider = 'openai';
    }
  }

  const defaultModel =
    provider === 'gemini'
      ? 'gemini-2.5-flash'
      : provider === 'local-kaggle-ml'
        ? localInfo.metadata?.valTop1Accuracy
          ? `ResNet-34 · Kaggle PlantVillage (${localInfo.metadata.valTop1Accuracy}% val acc)`
          : 'ResNet-34 · Kaggle PlantVillage (39 classes)'
        : 'gpt-4o-mini';

  const model =
    provider === 'local-kaggle-ml'
      ? defaultModel
      : (env.AI_MODEL || defaultModel).trim();

  const isConfigured =
    provider === 'gemini'
      ? Boolean(geminiApiKey)
      : provider === 'local-kaggle-ml'
        ? Boolean(localInfo.ready)
        : Boolean(openaiApiKey);

  const allowDemoFallback = (env.ALLOW_DEMO_FALLBACK || '').trim().toLowerCase() === 'true';

  return {
    port,
    provider,
    model,
    openaiApiKey,
    openaiBaseUrl,
    geminiApiKey,
    kaggleApiToken,
    localModelReady: localInfo.ready,
    localModelMetadata: localInfo.metadata,
    isConfigured,
    isKaggleConfigured: Boolean(kaggleApiToken),
    allowDemoFallback,
  };
}
