import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import readline from 'node:readline';
import { AiServiceError, normalizeAnalysisResult } from './aiClient.js';
import { formatCropNameKn, formatDiseaseNameKn } from './kannadaLocalization.js';
import { enrichAnalysisWithKnowledgeBase, searchKnowledgeBase } from './knowledgeBase.js';
import { normalizeStressFingerprint } from '../src/utils/plantStressFingerprint.js';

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

export function buildGuidanceFromClassification({
  parsedLabel,
  topPred,
  runnerUps,
  topDiseasedPredictions = [],
  diseasedProbabilitySum = 0,
  healthyProbabilitySum = 0,
  backgroundProbability,
  sharpness,
  qualityMetrics = {},
  lesionMetrics = {},
  knowledgeBase,
  metadata,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const confidence = Math.round(topPred.probability);
  const foliageRatio = Number(qualityMetrics.foliageRatio ?? 0.5);
  const centerFoliageRatio = Number(qualityMetrics.centerFoliageRatio ?? foliageRatio);
  const greenRatio = Number(qualityMetrics.greenRatio ?? 0.25);
  const flatUiRatio = Number(qualityMetrics.flatUiRatio ?? 0);
  const gridLineCount = Number(qualityMetrics.gridLineCount ?? 0);
  const meanLuminance = Number(qualityMetrics.meanLuminance ?? 120);

  const brownRatio = Number(lesionMetrics.brownLesionRatio ?? 0);
  const yellowRatio = Number(lesionMetrics.yellowChlorosisRatio ?? 0);
  const whiteRatio = Number(lesionMetrics.whitePowderyRatio ?? 0);
  const overallLesionRatio = Number(lesionMetrics.overallLesionRatio ?? 0);

  const hasBrownSpots = brownRatio >= 0.075;
  const hasPowderyPatches = whiteRatio >= 0.045;
  const hasYellowing = yellowRatio >= 0.07;
  const hasStrongLesionEvidence =
    hasBrownSpots || hasPowderyPatches || hasYellowing || overallLesionRatio >= 0.095;
  const totalLeafSignal = Math.max(confidence, diseasedProbabilitySum + healthyProbabilitySum);

  const likelyCollage = gridLineCount >= 2 && foliageRatio < 0.72;
  const likelyScreenshot =
    (flatUiRatio > 0.56 && greenRatio < 0.18 && gridLineCount >= 1) ||
    (flatUiRatio > 0.72 && foliageRatio < 0.06);
  const isPureBackground =
    (backgroundProbability > 88 && totalLeafSignal < 15 && !hasStrongLesionEvidence) ||
    (foliageRatio < 0.055 && centerFoliageRatio < 0.07);
  const likelySmallLeaf =
    !isPureBackground &&
    ((foliageRatio < 0.15 && centerFoliageRatio < 0.2) ||
      (backgroundProbability > 76 && totalLeafSignal < 25 && !hasStrongLesionEvidence));
  const poorLighting = meanLuminance < 22 || meanLuminance > 246;
  const tooBlurry = sharpness < 12;
  const lowMatch = totalLeafSignal < 18 && !(foliageRatio >= 0.22 && hasStrongLesionEvidence);

  const isUnclear =
    likelyCollage ||
    likelyScreenshot ||
    isPureBackground ||
    likelySmallLeaf ||
    poorLighting ||
    tooBlurry ||
    lowMatch;

  let issueType = 'ok';
  if (likelyCollage) issueType = 'collage';
  else if (likelyScreenshot) issueType = 'screenshot';
  else if (isPureBackground) issueType = 'not_plant';
  else if (likelySmallLeaf) issueType = 'small_leaf';
  else if (poorLighting) issueType = 'lighting';
  else if (tooBlurry) issueType = 'blurry';
  else if (lowMatch) issueType = 'unclear';

  const coveragePoints = Math.min(40, Math.round((Math.max(foliageRatio, centerFoliageRatio) / 0.55) * 40));
  const sharpnessPoints = Math.min(30, Math.round((sharpness / 85) * 30));
  const lightingDist = Math.abs(meanLuminance - 128) / 128;
  const lightingPoints = Math.max(0, Math.round((1 - lightingDist) * 20));
  const clarityBonus = 10 - (likelyScreenshot || likelyCollage ? 10 : Math.round(Math.min(10, flatUiRatio * 12)));
  let qualityScore = Math.max(5, Math.min(99, coveragePoints + sharpnessPoints + lightingPoints + clarityBonus));

  if (issueType === 'screenshot') qualityScore = Math.min(qualityScore, 28);
  else if (issueType === 'collage') qualityScore = Math.min(qualityScore, 32);
  else if (issueType === 'not_plant') qualityScore = Math.min(qualityScore, 26);
  else if (issueType === 'small_leaf') qualityScore = Math.min(qualityScore, 44);
  else if (issueType === 'lighting' || issueType === 'blurry') qualityScore = Math.min(qualityScore, 36);
  else if (issueType === 'unclear') qualityScore = Math.min(qualityScore, 45);

  const cropLabel = isKn ? formatCropNameKn(parsedLabel.cropName) : parsedLabel.cropName;

  if (isUnclear) {
    const qualityMessages = {
      collage: isKn
        ? 'ಈ ಚಿತ್ರವು ಹಲವು ಫೋಟೋಗಳ ಕೊಲಾಜ್ ಅಥವಾ ಗ್ರಿಡ್‌ನಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು 1–2 ಎಲೆಗಳ ಒಂದೇ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಒಂದು ಎಲೆಯನ್ನು ಕ್ರಾಪ್ ಮಾಡಿ.'
        : 'This image appears to be a collage or multi-panel grid. Please upload a single close-up photo of the actual plant or crop down to one leaf.',
      screenshot: isKn
        ? 'ಈ ಚಿತ್ರವು ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ವೆಬ್‌ಪುಟದಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು ಪರದೆಯ ಚಿತ್ರದ ಬದಲು ನೈಜ ಸಸ್ಯದ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'This image appears to be a screenshot or webpage rather than a plant photo. Please upload a close-up photo of the actual plant.',
      not_plant: isKn
        ? 'ಚಿತ್ರದಲ್ಲಿ ಸಸ್ಯ ಅಥವಾ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ನೈಜ ಸಸ್ಯದ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'No plant or leaf was clearly detected in this image. Please upload a close-up photo of the actual plant in natural daylight.',
      small_leaf: isKn
        ? 'ಚಿತ್ರದಲ್ಲಿ ಎಲೆ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿದೆ ಅಥವಾ ದೂರದಲ್ಲಿದೆ. ಎಲೆಯ ಭಾಗ ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರಕ್ಕೆ ಕ್ರಾಪ್ ಮಾಡಿ ಅಥವಾ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'The leaf appears very small or far away in this frame. Crop closer around 1–2 leaves or upload a close-up photo of the actual plant.',
      lighting: isKn
        ? 'ಚಿತ್ರವು ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ ಅಥವಾ ಅತಿಯಾದ ಬೆಳಕಿನಿಂದ ಮಸುಕಾಗಿದೆ. ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಮತ್ತೆ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'The photo is too dark or overexposed to inspect clearly. Take another photo in natural daylight.',
      blurry: isKn
        ? 'ಫೋಟೋ ತುಂಬಾ ಮಸುಕಾಗಿದೆ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳ ಸ್ಪಷ್ಟವಾದ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'The photo appears too blurry or low-detail. Take a sharper close-up of 1–2 leaves in natural daylight.',
      unclear: isKn
        ? 'ಈ ಫೋಟೋದಿಂದ ಎಲೆಯ ಲಕ್ಷಣಗಳನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಪರೀಕ್ಷಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಹತ್ತಿರದ ಸ್ಪಷ್ಟ ಎಲೆಯ ಫೋಟೋವನ್ನು ಪ್ರಯತ್ನಿಸಿ.'
        : 'This photo does not show leaf details clearly enough for screening. Please try a closer, well-lit leaf photo.',
    };

    const qualityReason = qualityMessages[issueType] || qualityMessages.unclear;

    return {
      isClearImage: false,
      imageQuality: {
        passed: false,
        score: qualityScore,
        label: isKn ? 'ಸುಧಾರಣೆ ಅಗತ್ಯವಿದೆ' : 'Needs improvement',
        likelyPlantOrLeaf: issueType !== 'not_plant' && issueType !== 'screenshot',
        issueType,
        reasons: [qualityReason],
      },
      imageQualityNote: qualityReason,
      plantName: '',
      possibleDisease: isKn
        ? 'ನಿರ್ಧರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ — ಫೋಟೋವನ್ನು ಸುಧಾರಿಸಬೇಕಾಗಿದೆ'
        : 'Unable to determine — photo needs improvement',
      diseaseConfidence: null,
      confidence: 0,
      confidenceLabel: isKn ? 'ರೋಗ ಅಂದಾಜು ತಡೆಹಿಡಿಯಲಾಗಿದೆ' : 'Diagnosis withheld — improve photo first',
      statusTone: 'caution',
      severity: isKn ? 'ಫೋಟೋವನ್ನು ಸುಧಾರಿಸಬೇಕಾಗಿದೆ' : 'Photo needs improvement',
      summary: qualityReason,
      uncertaintyNote: isKn
        ? 'ಚಿತ್ರದ ಗುಣಮಟ್ಟದ ಅಂಕವು ಫೋಟೋ ಸ್ಪಷ್ಟತೆಯನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತದೆ, ರೋಗದ ಖಚಿತತೆಯನ್ನಲ್ಲ.'
        : 'Image quality is measured separately from disease confidence. No disease estimate was made from this unclear photo.',
      dependsOnContext: false,
      symptoms: [],
      alternativePossibilities: [],
      treatment: null,
    };
  }

  const cleanResultCommon = {
    isClearImage: true,
    imageQuality: {
      passed: true,
      score: qualityScore,
      label: isKn ? 'ಉತ್ತಮ ಫೋಟೋ ಗುಣಮಟ್ಟ' : 'Good photo quality',
      likelyPlantOrLeaf: true,
      issueType: 'ok',
      reasons: [
        isKn
          ? 'ಹತ್ತಿರದ ಸಸ್ಯದ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿದೆ.'
          : 'Close-up leaf details are clear enough for screening.',
      ],
    },
    diseaseConfidence: confidence,
  };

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

  // Strict healthy gate: only report Looks Healthy when model is strongly confident AND leaf lesions are minimal
  const overwhelmingHealthyModel =
    healthyProbabilitySum >= 85 && diseasedProbabilitySum < 8 && brownRatio < 0.14;
  const safeHealthyMatch =
    parsedLabel.isHealthy &&
    (overwhelmingHealthyModel ||
      (!hasStrongLesionEvidence &&
        diseasedProbabilitySum < 22 &&
        (confidence >= 55 || healthyProbabilitySum >= 72)));

  if (parsedLabel.isHealthy && !safeHealthyMatch) {
    const normalizedCrop = parsedLabel.cropName.toLowerCase();
    const sameCropDiseased = topDiseasedPredictions.find((item) => {
      const parsedAlt = parsePlantVillageLabel(item.rawClass);
      return parsedAlt.cropName.toLowerCase() === normalizedCrop && item.probability >= 8;
    });
    const strongDiseased =
      topDiseasedPredictions[0] && topDiseasedPredictions[0].probability >= 18
        ? topDiseasedPredictions[0]
        : null;
    const promotedDiseased = sameCropDiseased || strongDiseased;

    if (promotedDiseased) {
      const promotedLabel = parsePlantVillageLabel(promotedDiseased.rawClass);
      return buildGuidanceFromClassification({
        parsedLabel: promotedLabel,
        topPred: {
          rawClass: promotedDiseased.rawClass,
          probability: Math.max(
            promotedDiseased.probability,
            Math.min(72, Math.round(28 + diseasedProbabilitySum * 0.55 + overallLesionRatio * 100))
          ),
        },
        runnerUps: [topPred, ...runnerUps].filter((p) => p.rawClass !== promotedDiseased.rawClass),
        topDiseasedPredictions,
        diseasedProbabilitySum,
        healthyProbabilitySum,
        backgroundProbability,
        sharpness,
        qualityMetrics,
        lesionMetrics,
        knowledgeBase,
        metadata,
        language,
      });
    }

    // Visual lesions clearly visible on leaf, though classifier split across multiple crops
    const isPowderyPattern =
      hasPowderyPatches &&
      whiteRatio >= brownRatio &&
      !/spot|blight|scab|rot|scorch/i.test(topDiseasedPredictions[0]?.rawClass || '');
    const lesionConfidence = Math.max(
      42,
      Math.min(74, Math.round(32 + overallLesionRatio * 125 + diseasedProbabilitySum * 0.4))
    );

    const detectedSymptoms = [];
    if (hasBrownSpots || brownRatio >= 0.025) {
      detectedSymptoms.push(
        isKn
          ? 'ಎಲೆಯ ಮೇಲ್ಮೈ ಮತ್ತು ಅಂಚುಗಳಲ್ಲಿ ಕಂದು ಅಥವಾ ಗಾಢ ಬಣ್ಣದ ಮಚ್ಚೆಗಳು / ಸುಟ್ಟಂತಹ ಕಲೆಗಳು ಕಂಡುಬರುತ್ತಿವೆ.'
          : 'Brown, reddish-brown, or dark necrotic spots and scorched edges visible on the leaf blade.'
      );
    }
    if (hasYellowing || yellowRatio >= 0.025) {
      detectedSymptoms.push(
        isKn
          ? 'ಮಚ್ಚೆಗಳ ಸುತ್ತ ಹಳದಿ ಬಣ್ಣದ ಅಂಚು (chlorotic halo) ಅಥವಾ ಬಣ್ಣ ಮಾಸುವಿಕೆ ಕಾಣಿಸುತ್ತಿದೆ.'
          : 'Yellowing halos or pale chlorotic tissue around affected spots.'
      );
    }
    if (hasPowderyPatches || whiteRatio >= 0.03) {
      detectedSymptoms.push(
        isKn
          ? 'ಎಲೆಯ ಮೇಲ್ಭಾಗದಲ್ಲಿ ಬಿಳಿ ಅಥವಾ ಬೂದು ಬಣ್ಣದ ಪುಡಿ ಪದರ / ಮಸುಕು ಕಲೆಗಳು ಕಂಡುಬರುತ್ತಿವೆ.'
          : 'Pale, whitish, or dusty surface patches across parts of the leaf.'
      );
    }
    if (detectedSymptoms.length === 0) {
      detectedSymptoms.push(
        isKn
          ? 'ಎಲೆಯ ಅಂಗಾಂಶದಲ್ಲಿ ಅಸಹಜ ಬಣ್ಣ ಬದಲಾವಣೆ ಮತ್ತು ಒತ್ತಡದ ಲಕ್ಷಣಗಳು ಕಾಣಿಸುತ್ತಿವೆ.'
          : 'Irregular discoloration and localized leaf tissue stress visible across the foliage.'
      );
    }

    const combinedAlternatives = [
      ...topDiseasedPredictions
        .filter((p) => p.probability >= 2)
        .map((p) => {
          const alt = parsePlantVillageLabel(p.rawClass);
          return isKn
            ? `${formatCropNameKn(alt.cropName)}: ${formatDiseaseNameKn(alt.diseaseName)} (${p.probability}%)`
            : `${alt.cropName}: ${alt.diseaseName} (${p.probability}%)`;
        }),
      isKn
        ? 'ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಎಲೆ ಚುಕ್ಕೆ, ಶಿಲೀಂಧ್ರ ಅಂಗಮಾರಿ (Blight) ಅಥವಾ ಪೋಷಕಾಂಶ / ಬಿಸಿಲಿನ ಒತ್ತಡ'
        : 'Bacterial leaf spot, fungal blight, sunscald, or nutrient scorch (look-alikes)',
    ];

    const speciesNote =
      confidence >= 24
        ? isKn
          ? `${cropLabel} ಅಥವಾ ಇದೇ ರೀತಿಯ ತೋಟದ ಎಲೆ (ಅಂದಾಜು)`
          : `${parsedLabel.cropName}-like garden foliage (exact species unconfirmed)`
        : isKn
          ? 'ತೋಟದ / ಬೆಳೆ ಸಸ್ಯದ ಎಲೆ (ನಿಖರ ಪ್ರಭೇದ ಅನಿಶ್ಚಿತ)'
          : 'Garden / crop leaf (exact species uncertain)';

    return {
      ...cleanResultCommon,
      isClearImage: true,
      hasVerifiedTreatment: false,
      isUncertainResult: true,
      verifiedSource: '',
      diseaseConfidence: lesionConfidence,
      plantName: speciesNote,
      possibleDisease: isPowderyPattern
        ? isKn
          ? 'ಸಂಭಾವ್ಯ ಬೂದಿ ರೋಗ / ಮೇಲ್ಮೈ ಶಿಲೀಂಧ್ರ ಲಕ್ಷಣ (Powdery Mildew pattern)'
          : 'Possible Powdery Mildew / Surface Fungal Pattern'
        : isKn
          ? 'ಸಂಭಾವ್ಯ ಎಲೆ ಚುಕ್ಕೆ / ಅಂಗಮಾರಿ ರೋಗ (Fungal or Bacterial Leaf Spot pattern)'
          : 'Possible Leaf Spot / Necrotic Blight (Fungal or Bacterial pattern)',
      confidence: lesionConfidence,
      confidenceLabel: isKn
        ? 'ದೃಶ್ಯ ಮಚ್ಚೆ ಆಧಾರಿತ ಅಂದಾಜು (ಖಚಿತ ರೋಗಕಾರಕ ದೃಢೀಕರಿಸಿಲ್ಲ)'
        : 'Visual lesion match (possible pattern — unconfirmed pathogen)',
      statusTone: 'warning',
      severity: isKn
        ? 'ಎಲೆಯ ಮೇಲೆ ಸ್ಪಷ್ಟ ಮಚ್ಚೆಗಳು ಕಂಡುಬಂದಿವೆ — ಆರಂಭಿಕ ಆರೈಕೆ ಅಗತ್ಯ'
        : 'Visible leaf damage — Monitor & act early',
      summary: isKn
        ? `ಎಲೆಯ ಮೇಲೆ ಗೋಚರಿಸುವ ಕಂದು/ನಶಿಸಿದ ಮಚ್ಚೆಗಳು ಅಥವಾ ಬಣ್ಣ ಬದಲಾವಣೆಯನ್ನು ಗಮನಿಸಲಾಗಿದೆ. ಸ್ಥಳೀಯ Kaggle ResNet-34 ಮಾದರಿಯು ಹಲವು ಬೆಳೆಗಳ ರೋಗ ವರ್ಗಗಳ ನಡುವೆ ವಿಭಜಿತಗೊಂಡಿರುವುದರಿಂದ, ಇದನ್ನು ನಿರ್ದಿಷ್ಟ ಪ್ರಯೋಗಾಲಯ ದೃಢೀಕರಣವಲ್ಲದೆ ಸಾಮಾನ್ಯ ಸಂಭಾವ್ಯ ಎಲೆ ಚುಕ್ಕೆ / ಅಂಗಮಾರಿ ಲಕ್ಷಣವಾಗಿ ಪರಿಗಣಿಸಿ ಆರೈಕೆ ಪ್ರಾರಂಭಿಸಿ.`
        : `Visible leaf spots or tissue damage were detected on this leaf. Because the local PlantVillage model’s probabilities were split across multiple crop-specific classes, PlantCare AI avoided calling it healthy and flagged this as a possible leaf-spot / blight pattern rather than guessing a single crop pathogen.`,
      uncertaintyNote: isKn
        ? 'ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಚುಕ್ಕೆ, ಶಿಲೀಂಧ್ರ ರೋಗಗಳು, ಕೀಟಗಳ ಹಾನಿ ಅಥವಾ ಪೋಷಕಾಂಶ/ಬಿಸಿಲಿನ ಒತ್ತಡಗಳು ಒಂದೇ ರೀತಿ ಕಾಣಬಹುದು. ನಿಖರ ಗುರುತಿಸುವಿಕೆಗಾಗಿ ಹತ್ತಿರದ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.'
        : 'Fungal leaf spots, bacterial spots, insect feeding, and nutrient or heat scorch can look alike on a single photo. Confirm serious spread with a local extension specialist.',
      symptoms: detectedSymptoms,
      alternativePossibilities: combinedAlternatives,
      treatment: {
        immediateSteps: isKn
          ? [
              'ಕುಂಡದ ಸಸ್ಯವಾಗಿದ್ದರೆ, ಇತರ ಆರೋಗ್ಯಕರ ಸಸ್ಯಗಳಿಗೆ ರೋಗ ಹರಡದಂತೆ ದೂರ ಇರಿಸಿ.',
              'ಹೆಚ್ಚು ಮಚ್ಚೆಗಳಿರುವ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ಕತ್ತರಿಸಿ ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ (ಕಾಂಪೋಸ್ಟ್ ಮಾಡಬೇಡಿ).',
              'ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಮುಟ್ಟಿದ ನಂತರ ಕೈ ತೊಳೆಯಿರಿ ಮತ್ತು ಕತ್ತರಿಗಳನ್ನು ಸ್ಪಿರಿಟ್‌ನಿಂದ ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
            ]
          : [
              'If potted, move the plant slightly apart from healthy neighbors to reduce spore or bacterial splash spread.',
              'Snip off the most heavily spotted leaves with clean pruners and place them in household trash (not compost).',
              'Wash hands and wipe pruner blades with rubbing alcohol after handling spotted foliage.',
            ],
        lowRiskOptions: isKn
          ? [
              'ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ.',
              'ಒತ್ತೊತ್ತಾಗಿರುವ ಕೊಂಬೆಗಳನ್ನು ಸ್ವಲ್ಪ ಕತ್ತರಿಸಿ ಗಿಡದ ಸುತ್ತ ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ.',
              'ಮಣ್ಣಿನ ಹನಿಗಳು ಎಲೆಗಳಿಗೆ ಸಿಡಿಯದಂತೆ ಬುಡಕ್ಕೆ ಒಣ ಹುಲ್ಲು ಅಥವಾ ಒಣ ಎಲೆಗಳ ಮಲ್ಚ್ ಹಾಕಿ.',
            ]
          : [
              'Water only at the soil line in the morning so leaf surfaces stay dry and soil does not splash upward.',
              'Improve airflow around leaves by spacing pots/beds and lightly thinning crowded inner shoots.',
              'Add clean mulch over bare soil to block soil-borne splashback onto lower leaves.',
            ],
        productOptions: [],
        preventionSteps: isKn
          ? [
              'ಎಲೆಗಳು ಒದ್ದೆಯಾಗಿರುವಾಗ ಸಸ್ಯಗಳನ್ನು ಮುಟ್ಟಬೇಡಿ ಅಥವಾ ಕತ್ತರಿಸಬೇಡಿ.',
              'ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
            ]
          : [
              'Avoid pruning or brushing against foliage while leaves are wet with dew or rain.',
              'Check the undersides of lower leaves twice a week and clear fallen debris around the base.',
            ],
      },
    };
  }

  if (safeHealthyMatch) {
    return {
      ...cleanResultCommon,
      isClearImage: true,
      hasVerifiedTreatment: true,
      isUncertainResult: confidence < 50,
      verifiedSource: 'aliaskarakimbekov/plant-disease-bot-files (PlantVillage)',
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

  const hasVerifiedKbMatch = Boolean(kbRecord);
  const isUncertainResult = confidence < 55;
  const productOptions = [];
  if (
    hasVerifiedKbMatch &&
    !isUncertainResult &&
    !isViral &&
    kbRecord?.chemicalControl &&
    !/no direct cure|no reliable/i.test(kbRecord.chemicalControl)
  ) {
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
  }

  const valAccNote = metadata?.valTop1Accuracy
    ? isKn
      ? ` (Kaggle PlantVillage ಪರೀಕ್ಷಾ ಚಿತ್ರಗಳಲ್ಲಿ ${metadata.valTop1Accuracy}% ನಿಖರತೆ).`
      : ` (Evaluated at ${metadata.valTop1Accuracy}% Top-1 accuracy on Kaggle PlantVillage images).`
    : '.';

  return {
    isClearImage: true,
    hasVerifiedTreatment: hasVerifiedKbMatch && !isUncertainResult,
    isUncertainResult,
    verifiedSource: hasVerifiedKbMatch
      ? 'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution'
      : '',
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
      topDiseasedPredictions: Array.isArray(parsed.topDiseasedPredictions)
        ? parsed.topDiseasedPredictions
        : [],
      diseasedProbabilitySum: Number(parsed.diseasedProbabilitySum) || 0,
      healthyProbabilitySum: Number(parsed.healthyProbabilitySum) || 0,
      backgroundProbability: Number(parsed.backgroundProbability) || 0,
      sharpness: Number(parsed.sharpness) || 0,
      qualityMetrics: parsed.qualityMetrics || {},
      lesionMetrics: parsed.lesionMetrics || {},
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

    if (parsed.stressFingerprint) {
      normalized.stressFingerprint = normalizeStressFingerprint(parsed.stressFingerprint);
    }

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
