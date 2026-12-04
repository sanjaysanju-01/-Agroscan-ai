import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { Readable } from 'node:stream';
import { getServerConfig, loadDotEnv } from '../server/env.js';
import { validateAnalyzeImagePayload } from '../server/validation.js';
import {
  AiServiceError,
  analyzePlantWithAI,
  normalizeAnalysisResult,
} from '../server/aiClient.js';
import { createRequestHandler } from '../server/index.js';
import {
  buildPromptReferenceContext,
  enrichAnalysisWithKnowledgeBase,
  loadKaggleKnowledgeBase,
  parseCsvRecords,
  searchKnowledgeBase,
} from '../server/knowledgeBase.js';
import { downloadKaggleDatasetFile, KaggleApiError } from '../server/kaggleClient.js';
import { buildGuidanceFromClassification, parsePlantVillageLabel } from '../server/localMlClient.js';
import { answerPlantCareQuestion, generateLocalGroundedReply } from '../server/assistantClient.js';
import { formatCropNameKn, formatDiseaseNameKn } from '../server/kannadaLocalization.js';

// Minimal valid 1x1 PNG buffer (magic header + valid PNG bytes)
const VALID_PNG_BASE64 =
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=';

test('getServerConfig reads OpenAI, Gemini, and local-kaggle-ml settings cleanly', () => {
  const unconfigured = getServerConfig({}, { localModelReady: false });
  assert.equal(unconfigured.provider, 'openai');
  assert.equal(unconfigured.model, 'gpt-4o-mini');
  assert.equal(unconfigured.isConfigured, false);

  const localReady = getServerConfig(
    {},
    { localModelReady: true, localModelMetadata: { valTop1Accuracy: 94.2 } }
  );
  assert.equal(localReady.provider, 'local-kaggle-ml');
  assert.equal(localReady.isConfigured, true);
  assert.match(localReady.model, /94\.2%/);

  const uneditedPlaceholder = getServerConfig(
    {
      AI_PROVIDER: 'openai',
      OPENAI_API_KEY: 'your_openai_api_key_here',
    },
    { localModelReady: false }
  );
  assert.equal(uneditedPlaceholder.isConfigured, false);

  const openai = getServerConfig({ OPENAI_API_KEY: 'sk-test', AI_PROVIDER: 'openai' });
  assert.equal(openai.isConfigured, true);
  assert.equal(openai.model, 'gpt-4o-mini');

  const gemini = getServerConfig({ GEMINI_API_KEY: 'gm-test', AI_PROVIDER: 'gemini' });
  assert.equal(gemini.isConfigured, true);
  assert.equal(gemini.model, 'gemini-2.5-flash');
});

test('parsePlantVillageLabel formats healthy and diseased class labels cleanly', () => {
  const diseased = parsePlantVillageLabel('Tomato___Early_blight');
  assert.equal(diseased.cropName, 'Tomato');
  assert.equal(diseased.diseaseName, 'Early blight');
  assert.equal(diseased.isHealthy, false);

  const healthy = parsePlantVillageLabel('Apple___healthy');
  assert.equal(healthy.cropName, 'Apple');
  assert.equal(healthy.isHealthy, true);
});

test('loadDotEnv parses UTF-8 BOM, quoted values, and comments into process.env', () => {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'plantcare-env-'));
  const envPath = path.join(tempDir, '.env');
  fs.writeFileSync(
    envPath,
    '\uFEFF# Comment line\nPLANTCARE_TEST_KEY="sk-bom-123"\nexport PLANTCARE_TEST_PORT=3099\n',
    'utf8'
  );

  delete process.env.PLANTCARE_TEST_KEY;
  delete process.env.PLANTCARE_TEST_PORT;

  try {
    const loaded = loadDotEnv(envPath);
    assert.equal(loaded, true);
    assert.equal(process.env.PLANTCARE_TEST_KEY, 'sk-bom-123');
    assert.equal(process.env.PLANTCARE_TEST_PORT, '3099');
  } finally {
    delete process.env.PLANTCARE_TEST_KEY;
    delete process.env.PLANTCARE_TEST_PORT;
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
});

test('validateAnalyzeImagePayload enforces MIME type, magic bytes, and size limits', () => {
  const ok = validateAnalyzeImagePayload({
    imageDataUrl: `data:image/png;base64,${VALID_PNG_BASE64}`,
    fileName: 'leaf.png',
  });
  assert.equal(ok.valid, true);
  assert.equal(ok.mimeType, 'image/png');

  const badType = validateAnalyzeImagePayload({
    imageDataUrl: `data:image/gif;base64,${VALID_PNG_BASE64}`,
  });
  assert.equal(badType.valid, false);
  assert.equal(badType.status, 415);

  const spoofedMagic = validateAnalyzeImagePayload({
    imageDataUrl: `data:image/jpeg;base64,${VALID_PNG_BASE64}`,
  });
  assert.equal(spoofedMagic.valid, false);
  assert.equal(spoofedMagic.status, 400);
});

test('analyzePlantWithAI returns 503 AI_NOT_CONFIGURED when API key is missing', async () => {
  const config = getServerConfig({ AI_PROVIDER: 'openai' }, { localModelReady: false });
  await assert.rejects(
    () =>
      analyzePlantWithAI({
        config,
        base64Data: VALID_PNG_BASE64,
        mimeType: 'image/png',
        fileName: 'leaf.png',
      }),
    (err) => err instanceof AiServiceError && err.status === 503 && err.code === 'AI_NOT_CONFIGURED'
  );
});

test('analyzePlantWithAI parses and normalizes OpenAI vision JSON response', async () => {
  const config = getServerConfig({ AI_PROVIDER: 'openai', OPENAI_API_KEY: 'sk-test' });
  const mockFetch = async () => ({
    ok: true,
    json: async () => ({
      choices: [
        {
          message: {
            content: JSON.stringify({
              isClearImage: true,
              plantName: 'Tomato',
              possibleDisease: 'Possible Early Blight',
              confidence: 74,
              confidenceLabel: 'Moderate visual estimate',
              statusTone: 'warning',
              severity: 'Moderate',
              summary: 'Brown concentric spots on lower leaves.',
              uncertaintyNote: 'Could overlap with other leaf spots.',
              symptoms: ['Brown concentric rings', 'Yellowing halo'],
              alternativePossibilities: ['Septoria leaf spot'],
              treatment: {
                immediateSteps: ['Remove badly damaged lower leaves.'],
                lowRiskOptions: ['Water at soil level in the morning.'],
                productOptions: [
                  {
                    category: 'Copper-based fungicide',
                    highLevelUse: 'Protective foliar barrier.',
                    labelReminder: 'Follow product label and local regulations.',
                  },
                ],
                preventionSteps: ['Rotate crops next season.'],
              },
            }),
          },
        },
      ],
    }),
  });

  const result = await analyzePlantWithAI({
    config,
    base64Data: VALID_PNG_BASE64,
    mimeType: 'image/png',
    fileName: 'tomato.png',
    fetchImpl: mockFetch,
  });

  assert.equal(result.isDemo, false);
  assert.equal(result.provider, 'openai');
  assert.equal(result.plantName, 'Tomato');
  assert.equal(result.confidence, 74);
  assert.equal(result.treatment.productOptions.length, 1);
  assert.ok(result.treatment.safetyGuidance.pollinators);
});

test('normalizeAnalysisResult handles unclear images honestly without guessing', () => {
  const unclear = normalizeAnalysisResult(
    {
      isClearImage: false,
      imageQuality: {
        passed: false,
        score: 24,
        likelyPlantOrLeaf: false,
        issueType: 'screenshot',
        reasons: ['This appears to be a screenshot rather than a plant photo.'],
      },
      imageQualityNote: 'Photo is too blurry to inspect leaf spots.',
      plantName: 'Uncertain — plant not clearly visible',
      possibleDisease: 'Unable to determine — clearer photo needed',
      confidence: 0,
      treatment: {
        immediateSteps: ['Should be stripped when unclear'],
      },
    },
    { fileName: 'blurry.jpg', provider: 'gemini', model: 'gemini-2.5-flash' }
  );

  assert.equal(unclear.isDemo, false);
  assert.equal(unclear.isClearImage, false);
  assert.equal(unclear.confidence, 0);
  assert.equal(unclear.diseaseConfidence, null);
  assert.equal(unclear.imageQuality.passed, false);
  assert.equal(unclear.imageQuality.score, 24);
  assert.equal(unclear.treatment, null);
  assert.deepEqual(unclear.symptoms, []);
  assert.match(unclear.possibleDisease, /Unable to determine/i);
});

async function invokeHandler(handler, { method, url, body = null }) {
  const req = Readable.from(body ? [Buffer.from(JSON.stringify(body), 'utf8')] : []);
  req.method = method;
  req.url = url;
  req.destroy = () => {};

  let statusCode = 200;
  let headers = {};
  const chunks = [];

  const res = {
    writeHead(code, hdrs) {
      statusCode = code;
      headers = hdrs || {};
    },
    end(chunk) {
      if (chunk) chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(String(chunk)));
    },
  };

  await handler(req, res);
  const text = Buffer.concat(chunks).toString('utf8');
  return { status: statusCode, headers, json: text ? JSON.parse(text) : null };
}

test('HTTP handler /api/health and /api/analyze-plant return honest errors when unconfigured', async () => {
  const config = getServerConfig({ AI_PROVIDER: 'openai' }, { localModelReady: false });
  const handler = createRequestHandler({ config });

  const healthRes = await invokeHandler(handler, { method: 'GET', url: '/api/health' });
  assert.equal(healthRes.status, 200);
  assert.equal(healthRes.json.configured, false);
  assert.equal('openaiApiKey' in healthRes.json, false);

  const analyzeRes = await invokeHandler(handler, {
    method: 'POST',
    url: '/api/analyze-plant',
    body: {
      imageDataUrl: `data:image/png;base64,${VALID_PNG_BASE64}`,
      fileName: 'leaf.png',
    },
  });
  assert.equal(analyzeRes.status, 503);
  assert.equal(analyzeRes.json.code, 'AI_NOT_CONFIGURED');
});

test('kaggleClient rejects missing KAGGLE_API_TOKEN and knowledgeBase parses and enriches records', async () => {
  await assert.rejects(
    () =>
      downloadKaggleDatasetFile({
        kaggleApiToken: '',
        datasetRef: 'emmarex/plantdisease',
        fileName: 'test.csv',
      }),
    (err) => err instanceof KaggleApiError && err.status === 503
  );

  const csvRows = parseCsvRecords(
    'crop_type,disease_name,symptoms\nTomato,Early Blight,"Brown rings, yellow halo"\n'
  );
  assert.equal(csvRows.length, 1);
  assert.equal(csvRows[0].symptoms, 'Brown rings, yellow halo');

  const kb = loadKaggleKnowledgeBase();
  assert.equal(kb.loaded, true);
  assert.ok(kb.stats.diseaseRecordCount >= 70);
  assert.ok(kb.stats.plantVillageClassCount >= 38);

  const tomatoMatches = searchKnowledgeBase(kb, 'Tomato', 5);
  assert.ok(tomatoMatches.length >= 1);

  const promptContext = buildPromptReferenceContext(kb, { plantType: 'Tomato' });
  assert.match(promptContext, /PlantVillage/i);
  assert.match(promptContext, /Early Blight/i);

  const enriched = enrichAnalysisWithKnowledgeBase(
    {
      isClearImage: true,
      plantName: 'Tomato',
      possibleDisease: 'Tomato Early Blight',
    },
    kb
  );
  assert.equal(enriched.kaggleGrounding.matched, true);
  assert.match(enriched.kaggleGrounding.diseaseName, /Early Blight/i);

  const handler = createRequestHandler({
    config: getServerConfig({ KAGGLE_API_TOKEN: 'kg-test' }, { localModelReady: false }),
    knowledgeBase: kb,
  });
  const knowledgeRes = await invokeHandler(handler, {
    method: 'GET',
    url: '/api/knowledge?q=Tomato',
  });
  assert.equal(knowledgeRes.status, 200);
  assert.equal(knowledgeRes.json.loaded, true);
  assert.ok(knowledgeRes.json.records.length >= 1);
});

test('assistantClient uses scan context cautiously and avoids pretending to scan when none exists', async () => {
  const kb = loadKaggleKnowledgeBase();

  // Without scan context
  const noScanReply = generateLocalGroundedReply({
    question: 'What is wrong with this leaf?',
    scanContext: null,
    knowledgeBase: kb,
  });
  assert.equal(noScanReply.usedScanContext, false);
  assert.match(noScanReply.answer, /haven't analyzed a leaf photo yet/i);

  // With scan context
  const scanReply = generateLocalGroundedReply({
    question: 'How should I treat it?',
    scanContext: {
      isClearImage: true,
      plantName: 'Tomato (visual estimate)',
      possibleDisease: 'Early blight (possible diagnosis)',
      confidence: 47,
      treatment: {
        immediateSteps: ['Remove badly damaged lower leaves cleanly.'],
        lowRiskOptions: ['Water only at the soil line in the morning.'],
        productOptions: [
          {
            category: 'Copper-based fungicide',
            highLevelUse: 'Protects healthy foliage.',
          },
        ],
      },
    },
    knowledgeBase: kb,
  });
  assert.equal(scanReply.usedScanContext, true);
  assert.match(scanReply.answer, /possible diagnosis/i);
  assert.match(scanReply.answer, /follow the exact product label/i);

  // HTTP /api/assistant handler test (validation + grounded local response)
  const handler = createRequestHandler({
    config: getServerConfig({}, { localModelReady: true }),
    knowledgeBase: kb,
  });

  const emptyRes = await invokeHandler(handler, {
    method: 'POST',
    url: '/api/assistant',
    body: { question: '   ' },
  });
  assert.equal(emptyRes.status, 400);
  assert.equal(emptyRes.json.code, 'EMPTY_QUESTION');

  const okRes = await invokeHandler(handler, {
    method: 'POST',
    url: '/api/assistant',
    body: {
      question: 'How do I prevent powdery mildew?',
      scanContext: null,
    },
  });
  assert.equal(okRes.status, 200);
  assert.equal(okRes.json.reply.usedScanContext, false);
  assert.match(okRes.json.reply.answer, /Powdery Mildew/i);

  // Cloud LLM mock test
  const cloudReply = await answerPlantCareQuestion({
    config: getServerConfig({ AI_PROVIDER: 'openai', OPENAI_API_KEY: 'sk-test' }),
    question: 'What is wrong with this leaf?',
    scanContext: { plantName: 'Tomato', possibleDisease: 'Early blight', confidence: 75 },
    knowledgeBase: kb,
    fetchImpl: async () => ({
      ok: true,
      json: async () => ({
        choices: [{ message: { content: 'This appears to be a possible Early Blight match.' } }],
      }),
    }),
  });
  assert.equal(cloudReply.provider, 'openai');
  assert.equal(cloudReply.usedScanContext, true);

  // Kannada assistant & localization test
  assert.match(formatCropNameKn('Tomato'), /ಟೊಮೇಟೊ/);
  assert.match(formatDiseaseNameKn('Early blight'), /ಅರ್ಲಿ ಬ್ಲೈಟ್/);

  const knReply = await invokeHandler(handler, {
    method: 'POST',
    url: '/api/assistant',
    body: {
      question: 'ಈ ಎಲೆಗೆ ಏನಾಗಿದೆ?',
      language: 'kn',
      scanContext: {
        isClearImage: true,
        plantName: 'ಟೊಮೇಟೊ (Tomato)',
        possibleDisease: 'ಅರ್ಲಿ ಬ್ಲೈಟ್ (Early blight)',
        confidence: 78,
        symptoms: ['ಕಂದು ಚುಕ್ಕೆಗಳು'],
        treatment: { immediateSteps: ['ಬಾಧಿತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ.'] },
      },
    },
  });
  assert.equal(knReply.status, 200);
  assert.equal(knReply.json.reply.usedScanContext, true);
  assert.match(knReply.json.reply.answer, /ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ/);
});

test('buildGuidanceFromClassification flags visible leaf lesions rather than reporting Looks Healthy', () => {
  const kb = loadKaggleKnowledgeBase();

  // Case 1: Uncertain 28% Pepper_bell_healthy while leaf visibly has brown lesions
  const spottedLeafResult = buildGuidanceFromClassification({
    parsedLabel: parsePlantVillageLabel('Pepper,_bell___healthy'),
    topPred: { rawClass: 'Pepper,_bell___healthy', probability: 28 },
    runnerUps: [
      { rawClass: 'Cherry___healthy', probability: 22.8 },
      { rawClass: 'Apple___Apple_scab', probability: 5.8 },
      { rawClass: 'Apple___Black_rot', probability: 5.1 },
    ],
    topDiseasedPredictions: [
      { rawClass: 'Apple___Apple_scab', probability: 5.8 },
      { rawClass: 'Apple___Black_rot', probability: 5.1 },
    ],
    diseasedProbabilitySum: 24.5,
    healthyProbabilitySum: 56.0,
    backgroundProbability: 12.0,
    sharpness: 65,
    qualityMetrics: { foliageRatio: 0.62, centerFoliageRatio: 0.68, greenRatio: 0.52, meanLuminance: 128 },
    lesionMetrics: { brownLesionRatio: 0.14, yellowChlorosisRatio: 0.01, whitePowderyRatio: 0.0, overallLesionRatio: 0.15 },
    knowledgeBase: kb,
    metadata: { valTop1Accuracy: 94.2 },
    language: 'en',
  });

  assert.equal(spottedLeafResult.isClearImage, true);
  assert.equal(spottedLeafResult.statusTone, 'warning');
  assert.match(spottedLeafResult.possibleDisease, /Leaf Spot|Blight/i);
  assert.doesNotMatch(spottedLeafResult.possibleDisease, /Looks Healthy/i);
  assert.ok(spottedLeafResult.treatment.immediateSteps.length >= 2);
  assert.deepEqual(spottedLeafResult.treatment.productOptions, []);
  assert.equal(spottedLeafResult.isUncertainResult, true);

  // Case 2: Strong healthy consensus (98.9% healthySum, 0.1% diseasedSum) stays Healthy
  const trueHealthyResult = buildGuidanceFromClassification({
    parsedLabel: parsePlantVillageLabel('Cherry___healthy'),
    topPred: { rawClass: 'Cherry___healthy', probability: 46.5 },
    runnerUps: [{ rawClass: 'Apple___healthy', probability: 24.0 }],
    topDiseasedPredictions: [{ rawClass: 'Tomato___Late_blight', probability: 0.1 }],
    diseasedProbabilitySum: 0.1,
    healthyProbabilitySum: 98.9,
    backgroundProbability: 1.0,
    sharpness: 80,
    qualityMetrics: { foliageRatio: 0.72, centerFoliageRatio: 0.78, greenRatio: 0.66, meanLuminance: 122 },
    lesionMetrics: { brownLesionRatio: 0.055, yellowChlorosisRatio: 0.005, whitePowderyRatio: 0.023, overallLesionRatio: 0.082 },
    knowledgeBase: kb,
    metadata: { valTop1Accuracy: 94.2 },
    language: 'en',
  });

  assert.equal(trueHealthyResult.statusTone, 'healthy');
  assert.match(trueHealthyResult.possibleDisease, /Healthy/i);
});
