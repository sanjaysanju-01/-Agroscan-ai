import { buildPlantUserPrompt, PLANT_ANALYSIS_SYSTEM_PROMPT } from './plantPrompt.js';
import { buildPromptReferenceContext, enrichAnalysisWithKnowledgeBase } from './knowledgeBase.js';
import { KN_DEFAULT_SAFETY, KN_EXPERT_REMINDER } from './kannadaLocalization.js';

const DEFAULT_SAFETY = {
  people:
    'Wear gloves and eye protection when pruning damaged foliage or applying any garden treatment, and wash hands afterward.',
  pets:
    'Keep pets away from treated foliage until sprays have dried completely or per the product label.',
  pollinators:
    'Avoid spraying open flowers or during peak bee activity; apply treatments early morning or at dusk when pollinators are inactive.',
  edibleCrops:
    'Only use products explicitly labeled for edible crops, follow the label pre-harvest interval, and wash produce thoroughly.',
};

function asStringArray(value, fallback = []) {
  if (!Array.isArray(value)) return fallback;
  return value.map((item) => String(item || '').trim()).filter(Boolean);
}

/**
 * Normalizes and sanitizes the model JSON output into the UI's expected contract.
 * @param {unknown} raw
 * @param {{ fileName: string, provider: string, model: string }} meta
 */
export function normalizeAnalysisResult(raw, meta) {
  const obj = raw && typeof raw === 'object' ? raw : {};
  const isKn = meta?.language === 'kn';
  const safetyDefaults = isKn ? KN_DEFAULT_SAFETY : DEFAULT_SAFETY;
  const isClearImage = obj.isClearImage !== false;
  const rawConfidence = Number(obj.confidence);
  const confidence = Number.isFinite(rawConfidence)
    ? Math.max(0, Math.min(100, Math.round(rawConfidence)))
    : isClearImage
      ? 50
      : 0;

  const statusTone =
    obj.statusTone === 'healthy' || obj.statusTone === 'warning' || obj.statusTone === 'caution'
      ? obj.statusTone
      : isClearImage
        ? 'caution'
        : 'caution';

  const rawTreatment = obj.treatment && typeof obj.treatment === 'object' ? obj.treatment : {};
  const rawSafety =
    rawTreatment.safetyGuidance && typeof rawTreatment.safetyGuidance === 'object'
      ? rawTreatment.safetyGuidance
      : {};

  const productOptions = Array.isArray(rawTreatment.productOptions)
    ? rawTreatment.productOptions
        .filter((p) => p && typeof p === 'object' && p.category)
        .map((p) => ({
          category: String(p.category).trim(),
          highLevelUse: String(p.highLevelUse || '').trim(),
          labelReminder: String(
            p.labelReminder ||
              'Follow all product label instructions and local regulations. Never invent dosages.'
          ).trim(),
        }))
    : [];

  return {
    isDemo: false,
    isVerifiedDatabase: false,
    provider: meta.provider,
    model: meta.model,
    analyzedFileName: meta.fileName,
    isClearImage,
    imageQualityNote: String(obj.imageQualityNote || '').trim(),
    plantName: String(obj.plantName || 'Uncertain — plant not clearly identified').trim(),
    possibleDisease: String(
      obj.possibleDisease ||
        (isClearImage
          ? 'Uncertain visual pattern — further inspection needed'
          : 'Unable to determine — clearer photo needed')
    ).trim(),
    confidence,
    confidenceLabel: String(
      obj.confidenceLabel || (isClearImage ? 'Visual estimate' : 'Unclear image')
    ).trim(),
    statusTone,
    severity: String(
      obj.severity || (isClearImage ? 'Monitor closely' : 'Retake photo recommended')
    ).trim(),
    summary: String(
      obj.summary ||
        'Visual screening completed. Treat this result as a possible diagnosis rather than a certainty.'
    ).trim(),
    uncertaintyNote: String(
      obj.uncertaintyNote ||
        'Photo-based screening cannot confirm internal infections, soil issues, or subtle nutrient deficiencies.'
    ).trim(),
    dependsOnContext: obj.dependsOnContext !== false,
    contextPromptReason: String(
      obj.contextPromptReason ||
        'Treatment options and local product rules depend on your exact plant species and growing location.'
    ).trim(),
    symptoms: asStringArray(obj.symptoms, [
      'Review the leaf directly in natural daylight to confirm visible spots, discoloration, or pests.',
    ]),
    alternativePossibilities: asStringArray(obj.alternativePossibilities),
    treatment: {
      immediateSteps: asStringArray(rawTreatment.immediateSteps, [
        isClearImage
          ? 'Monitor the plant over the next few days and isolate potted plants if symptoms appear to spread.'
          : 'Take a sharper, well-lit close-up of 1–2 leaves before taking treatment actions.',
      ]),
      lowRiskOptions: asStringArray(rawTreatment.lowRiskOptions, [
        'Water at the soil line in the morning and maintain good airflow around foliage.',
      ]),
      productOptions,
      safetyGuidance: {
        people: String(rawSafety.people || safetyDefaults.people).trim(),
        pets: String(rawSafety.pets || safetyDefaults.pets).trim(),
        pollinators: String(rawSafety.pollinators || safetyDefaults.pollinators).trim(),
        edibleCrops: String(rawSafety.edibleCrops || safetyDefaults.edibleCrops).trim(),
      },
      preventionSteps: asStringArray(rawTreatment.preventionSteps, [
        isKn
          ? 'ಎಲೆಗಳ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗವನ್ನು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ ಹಾಗೂ ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.'
          : 'Inspect upper and lower leaf surfaces regularly and keep garden beds clean of fallen debris.',
      ]),
    },
    expertReminder: isKn
      ? KN_EXPERT_REMINDER
      : 'AI Visual Screening Notice: This analysis is an informational possible diagnosis generated from a single photo—not a verified laboratory test or guaranteed cure. For severe, rapid, or high-value crop issues, consult a local agricultural extension service or plant specialist.',
  };
}

export class AiServiceError extends Error {
  constructor(message, status = 502, code = 'AI_SERVICE_ERROR') {
    super(message);
    this.name = 'AiServiceError';
    this.status = status;
    this.code = code;
  }
}

function parseModelJson(text) {
  const trimmed = String(text || '').trim();
  if (!trimmed) {
    throw new AiServiceError('The AI service returned an empty response.', 502, 'AI_EMPTY_RESPONSE');
  }
  const stripped = trimmed
    .replace(/^```json\s*/i, '')
    .replace(/^```\s*/i, '')
    .replace(/\s*```$/, '');
  try {
    return JSON.parse(stripped);
  } catch {
    throw new AiServiceError(
      'The AI service returned an unreadable response format. Please try again.',
      502,
      'AI_INVALID_JSON'
    );
  }
}

function mapProviderHttpError(status, providerName) {
  if (status === 401 || status === 403) {
    return new AiServiceError(
      `The server’s ${providerName} API key was rejected. Check your server environment configuration.`,
      502,
      'AI_AUTH_FAILED'
    );
  }
  if (status === 429) {
    return new AiServiceError(
      'The AI service is temporarily rate-limited. Please wait a moment and retry.',
      429,
      'AI_RATE_LIMITED'
    );
  }
  return new AiServiceError(
    `The AI vision provider returned an error (HTTP ${status}). Please try again shortly.`,
    502,
    'AI_UPSTREAM_ERROR'
  );
}

/**
 * Calls the configured vision-capable AI provider (OpenAI or Gemini).
 */
export async function analyzePlantWithAI({
  config,
  base64Data,
  mimeType,
  fileName,
  plantType = '',
  location = '',
  language = 'en',
  knowledgeBase = null,
  fetchImpl = fetch,
}) {
  if (!config.isConfigured) {
    const keyName = config.provider === 'gemini' ? 'GEMINI_API_KEY' : 'OPENAI_API_KEY';
    throw new AiServiceError(
      language === 'kn'
        ? `ಸರ್ವರ್‌ನಲ್ಲಿ AI ಸಸ್ಯ ವಿಶ್ಲೇಷಣೆ ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ (${keyName} ಅಗತ್ಯವಿದೆ).`
        : `AI plant analysis is not configured on the server (missing ${keyName}).`,
      503,
      'AI_NOT_CONFIGURED'
    );
  }

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 35000);
  const referenceContext = buildPromptReferenceContext(knowledgeBase, { plantType });
  const userPrompt = buildPlantUserPrompt({ plantType, location, referenceContext, language });

  try {
    if (config.provider === 'gemini') {
      const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(
        config.model
      )}:generateContent`;

      const response = await fetchImpl(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-goog-api-key': config.geminiApiKey,
        },
        signal: controller.signal,
        body: JSON.stringify({
          systemInstruction: {
            parts: [{ text: PLANT_ANALYSIS_SYSTEM_PROMPT }],
          },
          contents: [
            {
              role: 'user',
              parts: [
                { text: userPrompt },
                {
                  inlineData: {
                    mimeType,
                    data: base64Data,
                  },
                },
              ],
            },
          ],
          generationConfig: {
            temperature: 0.2,
            responseMimeType: 'application/json',
          },
        }),
      });

      if (!response.ok) {
        throw mapProviderHttpError(response.status, 'Gemini');
      }

      const data = await response.json();
      const text = data?.candidates?.[0]?.content?.parts?.[0]?.text;
      const parsed = parseModelJson(text);
      const normalized = normalizeAnalysisResult(parsed, {
        fileName,
        provider: 'gemini',
        model: config.model,
        language,
      });
      return enrichAnalysisWithKnowledgeBase(normalized, knowledgeBase);
    }

    // Default: OpenAI / OpenAI-compatible Chat Completions Vision API
    const response = await fetchImpl(`${config.openaiBaseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${config.openaiApiKey}`,
      },
      signal: controller.signal,
      body: JSON.stringify({
        model: config.model,
        temperature: 0.2,
        response_format: { type: 'json_object' },
        messages: [
          { role: 'system', content: PLANT_ANALYSIS_SYSTEM_PROMPT },
          {
            role: 'user',
            content: [
              { type: 'text', text: userPrompt },
              {
                type: 'image_url',
                image_url: {
                  url: `data:${mimeType};base64,${base64Data}`,
                  detail: 'high',
                },
              },
            ],
          },
        ],
      }),
    });

    if (!response.ok) {
      throw mapProviderHttpError(response.status, 'OpenAI');
    }

    const data = await response.json();
    const text = data?.choices?.[0]?.message?.content;
    const parsed = parseModelJson(text);
    const normalized = normalizeAnalysisResult(parsed, {
      fileName,
      provider: config.provider,
      model: config.model,
      language,
    });
    return enrichAnalysisWithKnowledgeBase(normalized, knowledgeBase);
  } catch (error) {
    if (error instanceof AiServiceError) throw error;
    if (error?.name === 'AbortError') {
      throw new AiServiceError(
        'The AI analysis request timed out. Please retry with a clear photo.',
        504,
        'AI_TIMEOUT'
      );
    }
    throw new AiServiceError(
      'Unable to reach the AI vision service right now. Check your network and try again.',
      502,
      'AI_NETWORK_ERROR'
    );
  } finally {
    clearTimeout(timeoutId);
  }
}
