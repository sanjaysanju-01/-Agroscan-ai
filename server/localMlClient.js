import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { AiServiceError, normalizeAnalysisResult } from './aiClient.js';
import { formatCropNameKn, formatDiseaseNameKn } from './kannadaLocalization.js';
import { enrichAnalysisWithKnowledgeBase, searchKnowledgeBase } from './knowledgeBase.js';

const MODEL_PATH = path.resolve(process.cwd(), 'models', 'best_resnet34_plantdisease.pth');
const METADATA_PATH = path.resolve(process.cwd(), 'models', 'model_metadata.json');
const WORKER_SCRIPT_PATH = path.resolve(process.cwd(), 'ml', 'inference_worker.py');

export function getLocalModelStatus() {
  if (!fs.existsSync(MODEL_PATH)) {
    return { ready: false, metadata: null };
  }
  let metadata = null;
  if (fs.existsSync(METADATA_PATH)) {
    try {
      metadata = JSON.parse(fs.readFileSync(METADATA_PATH, 'utf8'));
    } catch {
      metadata = null;
    }
  }
  return { ready: true, metadata };
}

export function parsePlantVillageLabel(rawClass) {
  const parts = String(rawClass || '').split('___');
  const rawCrop = (parts[0] || 'Unknown plant').replace(/[,_]+/g, ' ').trim();
  const rawDisease = (parts[1] || 'Unknown condition').replace(/[_]+/g, ' ').trim();
  const isHealthy = rawDisease.toLowerCase() === 'healthy';

  return {
    cropName: rawCrop,
    diseaseName: isHealthy ? 'No obvious disease signs detected (Healthy)' : rawDisease,
    isHealthy,
  };
}

function getPythonCommand(env = process.env) {
  if (env.PYTHON_EXECUTABLE && env.PYTHON_EXECUTABLE.trim()) {
    return { cmd: env.PYTHON_EXECUTABLE.trim(), baseArgs: [] };
  }
  if (process.platform === 'win32') {
    const localAppData = env.LOCALAPPDATA || '';
    const candidate313 = localAppData
      ? path.join(localAppData, 'Programs', 'Python', 'Python313', 'python.exe')
      : '';
    if (candidate313 && fs.existsSync(candidate313)) {
      return { cmd: candidate313, baseArgs: [] };
    }
    return { cmd: 'py', baseArgs: ['-3.13'] };
  }
  return { cmd: 'python3', baseArgs: [] };
}

// Persistent warm Python inference worker so ResNet-34 loads once and responds in ~80ms per scan
let workerState = null;

function ensureWorkerReady() {
  if (workerState && workerState.process && !workerState.process.killed) {
    return workerState.readyPromise;
  }

  const { cmd, baseArgs } = getPythonCommand();
  const child = spawn(cmd, [...baseArgs, '-u', WORKER_SCRIPT_PATH], {
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  const pending = new Map();
  let nextReqId = 1;
  let resolveReady;
  let rejectReady;

  const readyPromise = new Promise((resolve, reject) => {
    resolveReady = resolve;
    rejectReady = reject;
  });

  const rl = readline.createInterface({ input: child.stdout });
  let stderrText = '';

  child.stderr.on('data', (chunk) => {
    stderrText += chunk.toString('utf8');
  });

  rl.on('line', (line) => {
    let msg;
    try {
      msg = JSON.parse(line);
    } catch {
      return;
    }

    if (msg.ready) {
      resolveReady();
      return;
    }

    const entry = pending.get(msg.id);
    if (!entry) return;
    pending.delete(msg.id);
    clearTimeout(entry.timer);

    if (msg.error) {
      entry.reject(new AiServiceError(msg.error, 502, 'LOCAL_MODEL_ERROR'));
    } else {
      entry.resolve(msg.result);
    }
  });

  child.on('exit', (code) => {
    const err = new AiServiceError(
      `Local ML worker exited unexpectedly (code ${code}): ${stderrText.slice(0, 200)}`,
      500,
      'LOCAL_MODEL_ERROR'
    );
    rejectReady(err);
    for (const entry of pending.values()) {
      clearTimeout(entry.timer);
      entry.reject(err);
    }
    pending.clear();
    workerState = null;
  });

  workerState = {
    process: child,
    readyPromise,
    request(imagePath) {
      return new Promise((resolve, reject) => {
        const id = nextReqId++;
        const timer = setTimeout(() => {
          pending.delete(id);
          reject(new AiServiceError('Local ML inference timed out.', 504, 'LOCAL_MODEL_TIMEOUT'));
        }, 30000);

        pending.set(id, { resolve, reject, timer });
        child.stdin.write(JSON.stringify({ id, imagePath }) + '\n');
      });
    },
  };

  return readyPromise;
}

async function runLocalInference(imagePath) {
  await ensureWorkerReady();
  return workerState.request(imagePath);
}

function buildGuidanceFromClassification({
  parsedLabel,
  topPred,
  runnerUps,
  backgroundProbability,
  sharpness,
  knowledgeBase,
  metadata,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const confidence = Math.round(topPred.probability);
  const isPureBackground = backgroundProbability > 85 && confidence < 12;
  const isUnclear = isPureBackground || sharpness < 10 || confidence < 18;

  const cropLabel = isKn ? formatCropNameKn(parsedLabel.cropName) : parsedLabel.cropName;
  const diseaseLabel = isKn
    ? parsedLabel.isHealthy
      ? 'ಯಾವುದೇ ಸ್ಪಷ್ಟ ರೋಗ ಲಕ್ಷಣ ಕಂಡುಬಂದಿಲ್ಲ (ಆರೋಗ್ಯಕರ / Healthy)'
      : formatDiseaseNameKn(parsedLabel.diseaseName)
    : parsedLabel.diseaseName;

  if (isUnclear) {
    return {
      isClearImage: false,
      imageQualityNote: isKn
        ? isPureBackground
          ? 'ಚಿತ್ರದಲ್ಲಿ ಸಸ್ಯದ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಂಡುಬಂದಿಲ್ಲ. ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳನ್ನು ಸ್ಕ್ಯಾನರ್ ಚೌಕಟ್ಟಿನೊಳಗೆ ಹಿಡಿದು ಫೋಟೋ ತೆಗೆಯಿರಿ.'
          : sharpness < 10
            ? 'ಫೋಟೋ ಸ್ವಲ್ಪ ಮಸುಕಾಗಿದೆ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳ ಹೆಚ್ಚು ಸ್ಪಷ್ಟವಾದ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
            : 'ವಿಶ್ವಾಸಾರ್ಹ ಅಂದಾಜು ನೀಡಲು ಮಾದರಿಯ ವಿಶ್ವಾಸ ಮಟ್ಟ ಕಡಿಮೆ ಇದೆ. ಬೆಳಕಿನಲ್ಲಿ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋ ಪ್ರಯತ್ನಿಸಿ.'
        : isPureBackground
          ? 'No plant leaf was clearly detected in the frame. Hold 1–2 leaves inside the scanner guide in natural daylight.'
          : sharpness < 10
            ? 'The photo appears blurry or low-detail. Take a sharper close-up of 1–2 leaves in natural daylight.'
            : 'The model confidence is too low to make a reliable estimate. Try a closer, well-lit leaf photo.',
      plantName: isKn ? 'ಅನಿಶ್ಚಿತ — ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಗುರುತಿಸಲಾಗಿಲ್ಲ' : 'Uncertain — leaf not clearly matched',
      possibleDisease: isKn
        ? 'ನಿರ್ಧರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ — ಹೆಚ್ಚು ಸ್ಪಷ್ಟ ಎಲೆಯ ಫೋಟೋ ಅಗತ್ಯವಿದೆ'
        : 'Unable to determine reliably — clearer leaf photo needed',
      confidence: isPureBackground ? 0 : Math.min(confidence, 30),
      confidenceLabel: isKn ? 'ಅಸ್ಪಷ್ಟ / ಕಡಿಮೆ ಹೊಂದಾಣಿಕೆ' : 'Unclear / low match',
      statusTone: 'caution',
      severity: isKn ? 'ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಲು ಸಲಹೆ' : 'Retake photo recommended',
      summary: isKn
        ? 'ಈ ಚಿತ್ರಕ್ಕೆ ಸ್ಥಳೀಯ Kaggle ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯು ಸ್ಪಷ್ಟ ಹೊಂದಾಣಿಕೆ ಕಂಡುಹಿಡಿಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಸ್ಪಷ್ಟ ಎಲೆ ಫೋಟೋ ಪರಿಶೀಲಿಸುವವರೆಗೆ ಚಿಕಿತ್ಸೆಯನ್ನು ಅಂದಾಜಿಸಬೇಡಿ.'
        : 'The local Kaggle-trained vision model could not find a clear, reliable leaf match for this image. Avoid guessing treatments until a sharper leaf close-up is checked.',
      uncertaintyNote: isKn
        ? `ಹತ್ತಿರದ ಅಂದಾಜು: ${cropLabel} (${diseaseLabel}) — ${confidence}%.`
        : isPureBackground
          ? `Background score was ${backgroundProbability}% with no strong leaf pattern.`
          : `Closest leaf candidate was ${parsedLabel.cropName} (${parsedLabel.diseaseName}) at ${confidence}% probability.`,
      symptoms: [
        isKn
          ? 'ಈ ಫೋಟೋದಲ್ಲಿ ಎಲೆಯ ವಿವರಗಳು ಅಥವಾ ಚುಕ್ಕೆಗಳು ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿಲ್ಲ.'
          : 'Leaf details or spots are not clearly visible in this photo.',
      ],
      alternativePossibilities: runnerUps.map((p) => {
        const alt = parsePlantVillageLabel(p.rawClass);
        return isKn
          ? `${formatCropNameKn(alt.cropName)} — ${alt.isHealthy ? 'ಆರೋಗ್ಯಕರ (Healthy)' : formatDiseaseNameKn(alt.diseaseName)} (${p.probability}%)`
          : `${alt.cropName} — ${alt.diseaseName} (${p.probability}%)`;
      }),
      treatment: {
        immediateSteps: [
          isKn
            ? 'ಹೊರಗೆ ಅಥವಾ ಕಿಟಕಿಯ ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳನ್ನು ಚೌಕಟ್ಟಿನೊಳಗೆ ಇಟ್ಟು ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
            : 'Retake the photo outdoors or near a bright window with 1–2 leaves centered inside the scanner guide frame.',
        ],
        lowRiskOptions: [
          isKn
            ? 'ಪರಿಶೀಲಿಸುವಾಗ ಮಣ್ಣಿಗೆ ಸಮನಾಗಿ ನೀರು ಹಾಕಿ ಮತ್ತು ಎಲೆಗಳ ಸುತ್ತ ಗಾಳಿ ಸಂಚಾರ ಕಾಪಾಡಿ.'
            : 'While checking in person, keep soil evenly moist at the root zone and ensure good airflow around leaves.',
        ],
        productOptions: [],
        preventionSteps: [
          isKn
            ? 'ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಎಲೆಯ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗ ಎರಡನ್ನೂ ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.'
            : 'Inspect both upper and lower leaf surfaces regularly in good daylight.',
        ],
      },
    };
  }

  const kbCandidates = searchKnowledgeBase(
    knowledgeBase,
    `${parsedLabel.cropName} ${parsedLabel.isHealthy ? '' : parsedLabel.diseaseName}`,
    3
  );
  const kbRecord = kbCandidates[0] || null;

  const isViral = /virus|mosaic|curl|huanglongbing|greening/i.test(parsedLabel.diseaseName);
  const isBacterial = /bacterial|canker|rot/i.test(parsedLabel.diseaseName);

  const confidenceLabel = isKn
    ? confidence >= 80
      ? 'ಬಲವಾದ ದೃಶ್ಯ ಹೊಂದಾಣಿಕೆ (ಸ್ಥಳೀಯ ಮಾದರಿ)'
      : confidence >= 50
        ? 'ಮಧ್ಯಮ ದೃಶ್ಯ ಅಂದಾಜು (ಸ್ಥಳೀಯ ಮಾದರಿ)'
        : 'ಕಡಿಮೆ ದೃಶ್ಯ ಅಂದಾಜು (ಪರ್ಯಾಯಗಳನ್ನು ಗಮನಿಸಿ)'
    : confidence >= 80
      ? 'Strong visual match (local Kaggle model)'
      : confidence >= 50
        ? 'Moderate visual estimate (local Kaggle model)'
        : 'Low visual estimate (check alternatives)';

  const alternativePossibilities = runnerUps
    .filter((p) => p.probability >= 4)
    .map((p) => {
      const alt = parsePlantVillageLabel(p.rawClass);
      return isKn
        ? `${formatCropNameKn(alt.cropName)}: ${alt.isHealthy ? 'ಆರೋಗ್ಯಕರ (Healthy)' : formatDiseaseNameKn(alt.diseaseName)} (${p.probability}%)`
        : `${alt.cropName}: ${alt.diseaseName} (${p.probability}%)`;
    });

  if (parsedLabel.isHealthy) {
    return {
      isClearImage: true,
      plantName: isKn ? `${cropLabel} (ದೃಶ್ಯ ಅಂದಾಜು)` : `${parsedLabel.cropName} (visual estimate)`,
      possibleDisease: isKn
        ? 'ಯಾವುದೇ ಸ್ಪಷ್ಟ ರೋಗ ಲಕ್ಷಣ ಕಂಡುಬಂದಿಲ್ಲ (ಆರೋಗ್ಯಕರ / Healthy)'
        : 'No obvious disease signs detected (Looks Healthy)',
      confidence,
      confidenceLabel,
      statusTone: 'healthy',
      severity: isKn ? 'ಆರೋಗ್ಯಕರ — ನಿಯಮಿತ ಆರೈಕೆ ಮುಂದುವರಿಸಿ' : 'Looks healthy — Continue routine care',
      summary: isKn
        ? `ಸ್ಥಳೀಯ Kaggle ResNet-34 ಮಾದರಿಯು ಈ ಎಲೆಯನ್ನು ಆರೋಗ್ಯಕರ ${cropLabel} ಎಲೆಯಾಗಿ ಗುರುತಿಸಿದೆ (${confidence}% ಅಂದಾಜು). ಬೇರಿನ ಒತ್ತಡ ಅಥವಾ ಅಡಗಿರುವ ಕೀಟಗಳು ಒಂದೇ ಎಲೆಯಲ್ಲಿ ಕಾಣಿಸದಿರಬಹುದು.`
        : `The local Kaggle-trained ResNet-34 model classified this leaf as healthy ${parsedLabel.cropName} foliage (${confidence}% confidence). Because hidden pests or root stress may not appear on one leaf photo, treat this as an estimate.`,
      uncertaintyNote: isKn
        ? 'Kaggle PlantVillage ಎಲೆ ಚಿತ್ರಗಳ (38 ಎಲೆ ವರ್ಗಗಳು) ಮೇಲೆ ತರಬೇತಿ ನೀಡಲಾಗಿದೆ. ಒಂದೇ ರೀತಿಯ ಆರೋಗ್ಯಕರ ಎಲೆಗಳು ಹೋಲಿಕೆಯಾಗಬಹುದು.'
        : 'Trained on Kaggle PlantVillage leaf images (38 leaf classes + background). Visually similar healthy leaves or early-stage stress can overlap.',
      symptoms: isKn
        ? [
            'ಯಾವುದೇ ಶಿಲೀಂಧ್ರ ಮಚ್ಚೆಗಳು ಅಥವಾ ಬೂದಿ ಪದರವಿಲ್ಲದ ಸಮನಾದ ಹಸಿರು ಬಣ್ಣ',
            'ಸ್ಪಷ್ಟವಾದ ಎಲೆ ಅಂಚುಗಳು ಮತ್ತು ಸಹಜ ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ',
          ]
        : [
            'Consistent healthy leaf color without obvious fungal lesions or powdery patches',
            'Intact leaf margins and normal surface texture',
          ],
      alternativePossibilities,
      treatment: {
        immediateSteps: isKn
          ? [
              'ಈ ಆರೋಗ್ಯಕರ ಎಲೆಯ ಆಧಾರದ ಮೇಲೆ ಸಸ್ಯವನ್ನು ಪ್ರತ್ಯೇಕಿಸುವ ಅಥವಾ ಎಲೆ ಕತ್ತರಿಸುವ ಅಗತ್ಯವಿಲ್ಲ.',
              'ಸಣ್ಣ ಕೀಟಗಳು ಅಥವಾ ಆರಂಭಿಕ ಚುಕ್ಕೆಗಳಿಲ್ಲವೆಂದು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಲು ಕೆಳಗಿನ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ.',
            ]
          : [
              'No isolation or leaf removal is needed based on this healthy-looking sample.',
              'Check the undersides of a few lower leaves to confirm no hidden pests or early spots are developing.',
            ],
        lowRiskOptions: isKn
          ? [
              'ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನಿಯಮಿತವಾಗಿ ನೀರು ಹಾಕಿ.',
              'ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವ ಅಂತರ ಕಾಪಾಡಿ ಮತ್ತು ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
            ]
          : [
              'Continue watering steadily at the soil line in the morning rather than wetting foliage.',
              'Keep plants well spaced for airflow and clear fallen debris around the base.',
            ],
        productOptions: [],
        preventionSteps: isKn
          ? [
              'ಬಿಸಿ ಅಥವಾ ತೇವಾಂಶದ ಹವಾಮಾನದಲ್ಲಿ ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.',
              'ಗಿಡ ಕತ್ತರಿಸುವ ಕತ್ತರಿಗಳನ್ನು ಪ್ರತಿ ಗಿಡದ ನಂತರ ಶುದ್ಧಗೊಳಿಸಿ.',
            ]
          : [
              'Inspect foliage twice a week during warm or humid weather.',
              'Disinfect pruners between plants as a simple hygiene habit.',
            ],
      },
    };
  }

  const kbSymptoms = kbRecord?.symptoms
    ? kbRecord.symptoms.split(';').map((s) => s.trim()).filter(Boolean)
    : [];

  const productOptions = [];
  if (isViral) {
    productOptions.push({
      category: isKn
        ? 'ವೈರಸ್ ರೋಗಕ್ಕೆ ನೇರ ರಾಸಾಯನಿಕ ಔಷಧವಿಲ್ಲ (ಕೀಟ ವಾಹಕಗಳ ನಿಯಂತ್ರಣ ಮಾತ್ರ)'
        : 'No chemical cure for viral infections (insect vector management only if needed)',
      highLevelUse: isKn
        ? 'ಶಿಲೀಂಧ್ರನಾಶಕಗಳಿಂದ ಸಸ್ಯ ವೈರಸ್ ಗುಣವಾಗುವುದಿಲ್ಲ. ಬಿಳಿನೊಣ ಅಥವಾ ಗಿಡಹೇನುಗಳಂತಹ ಕೀಟಗಳು ಕಂಡುಬಂದರೆ ಮಾತ್ರ ಕಡಿಮೆ-ಅಪಾಯದ ಸಾಬೂನು ದ್ರಾವಣ ಅಥವಾ ಬೇವಿನ ಎಣ್ಣೆಯಂತಹ ಕ್ರಮಗಳನ್ನು ಪರಿಶೀಲಿಸಬಹುದು.'
        : 'Plant viruses cannot be cured by fungicides. Care focuses on managing sap-sucking vectors (such as whiteflies or aphids) using low-risk methods like insecticidal soap or neem oil if pests are present.',
      labelReminder: isKn
        ? 'ಕೀಟಗಳು ನಿಜವಾಗಿಯೂ ಇವೆಯೇ ಎಂದು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ, ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಅನುಸರಿಸಿ.'
        : 'Always verify pests are actually present, follow the product label and local regulations, and avoid spraying open flowers.',
    });
  } else if (kbRecord?.chemicalControl && !/no direct cure|no reliable/i.test(kbRecord.chemicalControl)) {
    productOptions.push({
      category: isKn
        ? `${kbRecord.chemicalControl} (Kaggle ಉಲ್ಲೇಖದ ಸಕ್ರಿಯ ಘಟಕ / ವರ್ಗ)`
        : `${kbRecord.chemicalControl} (active ingredient / category from Kaggle reference)`,
      highLevelUse: isKn
        ? 'ಆರೋಗ್ಯಕರ ಎಲೆಗಳಿಗೆ ರೋಗ ಹರಡುವುದನ್ನು ನಿಧಾನಗೊಳಿಸಲು ಆರಂಭಿಕ ಹಂತದಲ್ಲಿ ರಕ್ಷಣಾತ್ಮಕವಾಗಿ ಬಳಸಲಾಗುತ್ತದೆ; ಈಗಾಗಲೇ ಒಣಗಿದ ಅಥವಾ ಕಂದಾದ ಚುಕ್ಕೆಗಳನ್ನು ಇದು ಸರಿಪಡಿಸುವುದಿಲ್ಲ.'
        : 'Used preventively or at early onset to help protect healthy foliage from spreading spores or bacteria; it will not repair already damaged leaf tissue.',
      labelReminder: isKn
        ? 'ನಿಮ್ಮ ಬೆಳೆಗೆ ಅನುಮೋದಿತವಾಗಿದೆಯೇ ಎಂದು ಲೇಬಲ್ ಪರಿಶೀಲಿಸಿ, ಎಲ್ಲಾ ಲೇಬಲ್ ಸೂಚನೆಗಳು ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಪಾಲಿಸಿ; ಡೋಸೇಜ್ ಅಂದಾಜಿಸಬೇಡಿ.'
        : 'Verify your exact plant species is listed on the product label, follow all label directions and local regulations, and never invent dosages.',
    });
  } else {
    productOptions.push({
      category: isKn
        ? isBacterial
          ? 'ತಾಮ್ರ ಆಧಾರಿತ ಬ್ಯಾಕ್ಟೀರಿಯಾನಾಶಕ / ರಕ್ಷಣಾತ್ಮಕ ಸಿಂಪಡಣೆ (Copper-based)'
          : 'ತಾಮ್ರ ಆಧಾರಿತ ಶಿಲೀಂಧ್ರನಾಶಕ, ಸಲ್ಫರ್ ಅಥವಾ Bacillus subtilis ಜೈವಿಕ ಸಿಂಪಡಣೆ'
        : isBacterial
          ? 'Copper-based bactericide / protective spray'
          : 'Copper-based fungicide, sulfur, or biofungicide (e.g., Bacillus subtilis)',
      highLevelUse: isKn
        ? 'ನೈಸರ್ಗಿಕ ಆರೈಕೆ ಕ್ರಮಗಳ ನಂತರವೂ ರೋಗ ಹರಡುತ್ತಿದ್ದರೆ ಆರೋಗ್ಯಕರ ಎಲೆಗಳನ್ನು ರಕ್ಷಿಸಲು ಬಳಸಲಾಗುತ್ತದೆ; ಹಳೆಯ ಚುಕ್ಕೆಗಳು ಮತ್ತೆ ಹಸಿರಾಗುವುದಿಲ್ಲ.'
        : 'Applied as a protective surface treatment on healthy foliage to slow new spread after cultural care steps are in place; existing spots will not turn green again.',
      labelReminder: isKn
        ? 'ಬೆಳೆ ಅರ್ಹತೆ, ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳಿಗಾಗಿ ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಅನುಸರಿಸಿ.'
        : 'Follow the exact product label for crop eligibility, pre-harvest wait times, and local regulations.',
    });
  }

  const valAccNote = metadata?.valTop1Accuracy
    ? isKn
      ? ` (Kaggle PlantVillage ಪರೀಕ್ಷಾ ಚಿತ್ರಗಳಲ್ಲಿ ${metadata.valTop1Accuracy}% ನಿಖರತೆ).`
      : ` (Evaluated at ${metadata.valTop1Accuracy}% Top-1 accuracy on Kaggle PlantVillage images).`
    : '.';

  return {
    isClearImage: true,
    plantName: isKn ? `${cropLabel} (ದೃಶ್ಯ ಅಂದಾಜು)` : `${parsedLabel.cropName} (visual estimate)`,
    possibleDisease: isKn
      ? `${diseaseLabel} — ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ`
      : `${parsedLabel.diseaseName} (possible diagnosis)`,
    confidence,
    confidenceLabel,
    statusTone: confidence >= 70 ? 'warning' : 'caution',
    severity: isKn
      ? isViral
        ? 'ಹೆಚ್ಚಿನ ಗಮನ — ಕೀಟ ವಾಹಕಗಳನ್ನು ಪರಿಶೀಲಿಸಿ'
        : 'ಮಧ್ಯಮ — ಬೇಗನೆ ಗಮನಿಸಿ ಮತ್ತು ಕ್ರಮ ಕೈಗೊಳ್ಳಿ'
      : isViral
        ? 'High attention — Check for insect vectors'
        : 'Moderate — Monitor and act early',
    summary: isKn
      ? `ಸ್ಥಳೀಯ Kaggle ResNet-34 ಮಾದರಿಯು ${cropLabel} ಸಸ್ಯದಲ್ಲಿ ${diseaseLabel} ಗೆ ಹೊಂದಾಣಿಕೆಯಾಗುವ ದೃಶ್ಯ ಲಕ್ಷಣಗಳನ್ನು ಗುರುತಿಸಿದೆ${valAccNote} ಪೋಷಕಾಂಶದ ಕೊರತೆ ಅಥವಾ ಹವಾಮಾನದ ಒತ್ತಡವೂ ಇದೇ ರೀತಿ ಕಾಣಬಹುದಾದ್ದರಿಂದ ಇದನ್ನು ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯವೆಂದು ಪರಿಗಣಿಸಿ.`
      : `The local Kaggle-trained ResNet-34 model flagged visual patterns matching ${parsedLabel.cropName} ${parsedLabel.diseaseName}${valAccNote} Because nutrient deficiencies, weather stress, and look-alike spots can appear similar, treat this as a possible diagnosis rather than certainty.`,
    uncertaintyNote: isKn
      ? 'ತೋಟದ ಬೆಳಕು, ನೆರಳು ಅಥವಾ 38 PlantVillage ವರ್ಗಗಳ ಹೊರಗಿನ ಬೆಳೆಗಳು ಅಂದಾಜಿನ ಮೇಲೆ ಪರಿಣಾಮ ಬೀರಬಹುದು. ಚಿಕಿತ್ಸೆಗೂ ಮುನ್ನ ಎಲೆಯನ್ನು ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ.'
      : 'Field lighting, shadows, and crops outside the 38 Kaggle PlantVillage leaf classes can affect predictions. Compare symptoms in person before treating.',
    symptoms: isKn
      ? [
          `${cropLabel} ಎಲೆಯ ಮೇಲಿನ ಗುರುತುಗಳು ${diseaseLabel} ಲಕ್ಷಣಗಳನ್ನು ಹೋಲುತ್ತವೆ`,
          kbRecord?.symptoms
            ? `Kaggle ಉಲ್ಲೇಖ ಲಕ್ಷಣಗಳು: ${kbRecord.symptoms}`
            : 'ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಚುಕ್ಕೆಗಳ ಅಂಚು, ಹಳದಿ ವಲಯ ಮತ್ತು ಎಲೆಯ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ',
        ]
      : kbSymptoms.length > 0
        ? kbSymptoms
        : [
            `Leaf patterns visually resemble ${parsedLabel.diseaseName} on ${parsedLabel.cropName}`,
            'Compare spot borders, color halos, and leaf undersides in natural daylight',
          ],
    alternativePossibilities,
    treatment: {
      immediateSteps: isKn
        ? [
            'ಕುಂಡದ ಸಸ್ಯವಾಗಿದ್ದರೆ, ಅದೇ ಕುಟುಂಬದ ಆರೋಗ್ಯಕರ ಸಸ್ಯಗಳಿಂದ ಪ್ರತ್ಯೇಕಿಸಿ ಇಡಿ.',
            'ಗಿಡದಲ್ಲಿ ಸಾಕಷ್ಟು ಆರೋಗ್ಯಕರ ಎಲೆಗಳಿದ್ದರೆ, ಹೆಚ್ಚು ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ಕತ್ತರಿಸಿ ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ (ಕಾಂಪೋಸ್ಟ್ ಮಾಡಬೇಡಿ).',
            'ಎಲೆಗಳನ್ನು ಮುಟ್ಟಿದ ನಂತರ ಕೈ ತೊಳೆಯಿರಿ ಮತ್ತು ಕತ್ತರಿಗಳನ್ನು ಸ್ಪಿರಿಟ್/ಆಲ್ಕೋಹಾಲ್‌ನಿಂದ ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
          ]
        : [
            'If the plant is potted, isolate it away from neighboring healthy plants of the same family.',
            'Remove badly damaged leaves with clean pruners when sufficient healthy foliage remains, and dispose in household trash (do not compost).',
            'Wash hands and wipe pruner blades with rubbing alcohol between plants.',
          ],
      lowRiskOptions: isKn
        ? [
            'ಎಲೆಗಳು ಬೇಗ ಒಣಗಲು ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ; ಮಣ್ಣು ಎಲೆಗಳಿಗೆ ಸಿಡಿಯದಂತೆ ನೋಡಿ.',
            'ಒತ್ತೊತ್ತಾದ ಕೊಂಬೆಗಳನ್ನು ಸ್ವಲ್ಪ ಕತ್ತರಿಸಿ ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ.',
            kbRecord?.biologicalControl
              ? `Kaggle ಉಲ್ಲೇಖದ ಕಡಿಮೆ-ಅಪಾಯದ ಕ್ರಮಗಳು: ${kbRecord.biologicalControl}.`
              : 'ಗಿಡದ ಬುಡದಲ್ಲಿ ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ ಮತ್ತು ಒಣ ಮಲ್ಚ್ ಹಾಕಿ.',
          ]
        : [
            'Water only at the soil line early in the morning so leaves dry quickly and soil spores do not splash upward.',
            'Improve airflow by pruning crowded inner shoots and maintaining generous plant spacing.',
            kbRecord?.biologicalControl
              ? `Low-risk / biological practices noted in dataset: ${kbRecord.biologicalControl}.`
              : 'Clear fallen leaves and debris around the base of the plant and mulch bare soil.',
          ],
      productOptions,
      preventionSteps: isKn
        ? [
            kbRecord?.preventionMethod
              ? `ತಡೆಗಟ್ಟುವಿಕೆ ಸಲಹೆ (${kbRecord.preventionMethod})`
              : 'ಮುಂದಿನ ಹಂಗಾಮಿನಲ್ಲಿ ಬೆಳೆ ಬದಲಾವಣೆ (crop rotation) ಮಾಡಿ ಮತ್ತು ರೋಗ ನಿರೋಧಕ ತಳಿಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.',
            'ಎಲೆಗಳು ಒದ್ದೆಯಾಗಿರುವಾಗ ಸಸ್ಯಗಳನ್ನು ಮುಟ್ಟಬೇಡಿ ಅಥವಾ ಕತ್ತರಿಸಬೇಡಿ.',
            'ಲಕ್ಷಣಗಳು ಸ್ಥಿರವಾಗಿವೆಯೇ ಅಥವಾ ಹರಡುತ್ತಿವೆಯೇ ಎಂದು ಕೆಲವು ದಿನಗಳಿಗೊಮ್ಮೆ ಗಮನಿಸಿ.',
          ]
        : [
            kbRecord?.preventionMethod
              ? kbRecord.preventionMethod
              : 'Rotate susceptible crops to a new bed next season and choose resistant varieties when available.',
            'Avoid handling or pruning plants while foliage is wet.',
            'Take follow-up photos every few days to confirm whether symptoms stabilize or spread.',
          ],
    },
  };
}

/**
 * Runs local PyTorch ResNet-34 inference using the model trained on Kaggle PlantVillage.
 */
export async function analyzePlantWithLocalModel({
  base64Data,
  mimeType,
  fileName,
  language = 'en',
  knowledgeBase = null,
}) {
  const status = getLocalModelStatus();
  if (!status.ready) {
    throw new AiServiceError(
      language === 'kn'
        ? 'ಸ್ಥಳೀಯ Kaggle ML ಮಾದರಿ ಇನ್ನೂ ಸಿದ್ಧವಾಗಿಲ್ಲ.'
        : 'Local Kaggle ML model is not available yet. Run "npm run sync:kaggle-model" to download it.',
      503,
      'LOCAL_MODEL_NOT_TRAINED'
    );
  }

  const ext = mimeType === 'image/png' ? '.png' : mimeType === 'image/webp' ? '.webp' : '.jpg';
  const tempPath = path.join(
    os.tmpdir(),
    `plantcare-${Date.now()}-${Math.random().toString(16).slice(2)}${ext}`
  );

  try {
    fs.writeFileSync(tempPath, Buffer.from(base64Data, 'base64'));
    const parsed = await runLocalInference(tempPath);

    if (!Array.isArray(parsed.predictions) || parsed.predictions.length === 0) {
      throw new AiServiceError('Local ML model returned no predictions.', 502, 'LOCAL_MODEL_ERROR');
    }

    const [topPred, ...runnerUps] = parsed.predictions;
    const parsedLabel = parsePlantVillageLabel(topPred.rawClass);

    const rawResult = buildGuidanceFromClassification({
      parsedLabel,
      topPred,
      runnerUps,
      backgroundProbability: Number(parsed.backgroundProbability) || 0,
      sharpness: Number(parsed.sharpness) || 0,
      knowledgeBase,
      metadata: status.metadata,
      language,
    });

    const normalized = normalizeAnalysisResult(rawResult, {
      fileName,
      language,
      provider: 'local-kaggle-ml',
      model: status.metadata?.valTop1Accuracy
        ? `ResNet-34 · Kaggle PlantVillage (${status.metadata.valTop1Accuracy}% val acc)`
        : 'ResNet-34 · Kaggle PlantVillage (39 classes)',
    });

    return enrichAnalysisWithKnowledgeBase(normalized, knowledgeBase);
  } catch (error) {
    if (error instanceof AiServiceError) throw error;
    throw new AiServiceError(
      `Local Kaggle ML inference failed: ${error?.message || 'unknown error'}`,
      500,
      'LOCAL_MODEL_ERROR'
    );
  } finally {
    if (fs.existsSync(tempPath)) {
      fs.unlinkSync(tempPath);
    }
  }
}
