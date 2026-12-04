import test from 'node:test';
import assert from 'node:assert/strict';
import { formatFileSize, MAX_FILE_SIZE_BYTES, validatePlantImageFile } from '../src/utils/fileValidation.js';
import { getDemoAnalysisForInput } from '../src/data/demoResults.js';
import {
  getFriendlyCameraError,
  getNextFacingMode,
  isCameraApiSupported,
} from '../src/utils/cameraSupport.js';
import {
  buildContextualGuidance,
  buildTreatmentAndCarePlan,
} from '../src/utils/treatmentGuidance.js';
import {
  getFriendlySpeechError,
  getSpeechLocale,
  isSpeechRecognitionSupported,
  isSpeechSynthesisSupported,
} from '../src/utils/voiceSupport.js';
import {
  clearScanHistory,
  createScanHistoryEntry,
  deleteScanHistoryItem,
  isPlantNameIdentified,
  loadScanHistory,
  saveScanHistoryItem,
} from '../src/utils/scanHistoryStorage.js';
import {
  buildQualityFailureResult,
  evaluateImageQualityFromPixels,
} from '../src/utils/imageQualityCheck.js';
import {
  buildCropGuideDetails,
  getAllCropGuides,
  getLocalizedCropName,
  searchCropGuides,
} from '../src/utils/cropGuideBuilder.js';
import {
  appendObservationToField,
  attachCheckRecordToField,
  buildFieldMonitoringReminders,
  createFieldRecord,
  loadTrackedFields,
  persistTrackedFields,
} from '../src/utils/fieldTrackerStorage.js';
import { TRANSLATIONS } from '../src/i18n/translations.js';
import {
  AGROSIGNAL_FEATURE_VERSION,
  compareStressFingerprints,
  computeStressFingerprintFromPixels,
  findComparableScans,
} from '../src/utils/plantStressFingerprint.js';

test('validatePlantImageFile accepts JPG, PNG, and WEBP files within size limit', () => {
  assert.deepEqual(
    validatePlantImageFile({ name: 'leaf.jpg', type: 'image/jpeg', size: 1024 }),
    { valid: true }
  );
  assert.deepEqual(
    validatePlantImageFile({ name: 'leaf.png', type: 'image/png', size: 2048 }),
    { valid: true }
  );
  assert.deepEqual(
    validatePlantImageFile({ name: 'leaf.webp', type: 'image/webp', size: 4096 }),
    { valid: true }
  );
  // Extension fallback when browser omits MIME type
  assert.deepEqual(
    validatePlantImageFile({ name: 'garden-leaf.JPEG', type: '', size: 500 }),
    { valid: true }
  );
});

test('validatePlantImageFile rejects unsupported file formats, empty files, and oversized files', () => {
  const gifResult = validatePlantImageFile({ name: 'anim.gif', type: 'image/gif', size: 1000 });
  assert.equal(gifResult.valid, false);
  assert.match(gifResult.error, /JPG, PNG, or WEBP/i);

  const emptyResult = validatePlantImageFile({ name: 'empty.jpg', type: 'image/jpeg', size: 0 });
  assert.equal(emptyResult.valid, false);
  assert.match(emptyResult.error, /empty/i);

  const largeResult = validatePlantImageFile({
    name: 'huge.png',
    type: 'image/png',
    size: MAX_FILE_SIZE_BYTES + 1,
  });
  assert.equal(largeResult.valid, false);
  assert.match(largeResult.error, /10 MB/i);

  const missingResult = validatePlantImageFile(null);
  assert.equal(missingResult.valid, false);
});

test('formatFileSize formats bytes, KB, and MB cleanly', () => {
  assert.equal(formatFileSize(512), '512 B');
  assert.equal(formatFileSize(1536), '1.5 KB');
  assert.equal(formatFileSize(2 * 1024 * 1024), '2.00 MB');
});

test('getDemoAnalysisForInput returns clearly labeled demo results and structured treatment guidance', () => {
  const sampleResult = getDemoAnalysisForInput({
    sampleId: 'early-blight',
    fileName: 'tomato-leaf-sample.jpg',
  });
  assert.equal(sampleResult.isDemo, true);
  assert.equal(sampleResult.isVerifiedDatabase, false);
  assert.equal(sampleResult.inputKind, 'sample');
  assert.match(sampleResult.plantName, /Tomato/i);
  assert.ok(sampleResult.symptoms.length >= 3);
  assert.ok(sampleResult.treatment.immediateSteps.length >= 2);
  assert.ok(sampleResult.treatment.lowRiskOptions.length >= 2);
  assert.ok(sampleResult.treatment.productOptions.length >= 1);
  assert.ok(sampleResult.treatment.safetyGuidance.people);
  assert.ok(sampleResult.treatment.safetyGuidance.pets);
  assert.ok(sampleResult.treatment.safetyGuidance.pollinators);
  assert.ok(sampleResult.treatment.safetyGuidance.edibleCrops);
  assert.ok(sampleResult.treatment.preventionSteps.length >= 2);
  assert.match(sampleResult.expertReminder, /demo|general/i);

  const uploadA = getDemoAnalysisForInput({ fileName: 'my-rose-leaf.webp', fileSize: 12345 });
  const uploadB = getDemoAnalysisForInput({ fileName: 'my-rose-leaf.webp', fileSize: 12345 });
  assert.equal(uploadA.isDemo, true);
  assert.equal(uploadA.inputKind, 'upload');
  assert.equal(uploadA.possibleDisease, uploadB.possibleDisease);
  assert.match(uploadA.expertReminder, /No live AI model or verified treatment database/i);
});

test('cameraSupport helpers detect API support and return friendly errors', () => {
  assert.equal(isCameraApiSupported({ mediaDevices: { getUserMedia: () => {} } }), true);
  assert.equal(isCameraApiSupported({}), false);
  assert.equal(isCameraApiSupported(null), false);

  assert.match(getFriendlyCameraError({ name: 'NotAllowedError' }), /permission was denied/i);
  assert.match(getFriendlyCameraError({ name: 'NotFoundError' }), /no camera was found/i);
  assert.match(getFriendlyCameraError({ name: 'NotReadableError' }), /busy/i);
  assert.match(getFriendlyCameraError({ name: 'SecurityError' }), /HTTPS|localhost/i);
  assert.match(getFriendlyCameraError(new Error('unknown')), /upload a leaf photo/i);

  assert.equal(getNextFacingMode('environment'), 'user');
  assert.equal(getNextFacingMode('user'), 'environment');
});

test('buildContextualGuidance adapts notes for plant type, growing setting, and location', () => {
  const edibleResult = buildContextualGuidance({
    plantType: 'Roma tomato',
    growingSetting: 'edible',
    location: 'Oregon',
    hasProductOptions: true,
  });
  assert.equal(edibleResult.notes.length, 3);
  assert.match(edibleResult.notes[0], /Roma tomato/i);
  assert.match(edibleResult.notes[1], /pre-harvest/i);
  assert.match(edibleResult.notes[2], /Oregon/i);
  assert.match(edibleResult.extensionSuggestion, /Oregon/i);

  const defaultResult = buildContextualGuidance({});
  assert.equal(defaultResult.notes.length, 0);
  assert.match(defaultResult.extensionSuggestion, /agricultural extension service/i);
});

test('voiceSupport helpers detect speech APIs and map mic errors cleanly', () => {
  assert.equal(isSpeechRecognitionSupported({ webkitSpeechRecognition: function MockRec() {} }), true);
  assert.equal(isSpeechRecognitionSupported({}), false);

  assert.equal(
    isSpeechSynthesisSupported({
      speechSynthesis: { speak() {}, cancel() {} },
      SpeechSynthesisUtterance: function MockUtterance() {},
    }),
    true
  );
  assert.equal(isSpeechSynthesisSupported({}), false);

  assert.match(getFriendlySpeechError('not-allowed'), /permission was denied/i);
  assert.match(getFriendlySpeechError('audio-capture'), /no working microphone/i);
  assert.match(getFriendlySpeechError('no-speech'), /no speech was heard/i);
  assert.match(getFriendlySpeechError('network'), /speech service/i);
  assert.equal(getSpeechLocale('en'), 'en-US');
  assert.equal(getSpeechLocale('kn'), 'kn-IN');
  assert.match(getFriendlySpeechError('language-not-supported', 'kn'), /ಕನ್ನಡ/);
});

test('TRANSLATIONS has complete matching English and Kannada keys and localized helpers', () => {
  const enSections = Object.keys(TRANSLATIONS.en).sort();
  const knSections = Object.keys(TRANSLATIONS.kn).sort();
  assert.deepEqual(knSections, enSections);

  for (const section of enSections) {
    const enKeys = Object.keys(TRANSLATIONS.en[section]).sort();
    const knKeys = Object.keys(TRANSLATIONS.kn[section]).sort();
    assert.deepEqual(knKeys, enKeys, `Section ${section} keys must match in en and kn`);
  }

  const knInvalid = validatePlantImageFile({ name: 'anim.gif', type: 'image/gif', size: 100 }, 'kn');
  assert.equal(knInvalid.valid, false);
  assert.match(knInvalid.error, /JPG, PNG/);

  const knGuidance = buildContextualGuidance({
    plantType: 'ಟೊಮೇಟೊ',
    growingSetting: 'edible',
    location: 'ಬೆಂಗಳೂರು',
    language: 'kn',
  });
  assert.equal(knGuidance.notes.length, 3);
  assert.match(knGuidance.extensionSuggestion, /ಬೆಂಗಳೂರು/);
});

function createMemoryStorage() {
  const store = new Map();
  return {
    getItem(key) {
      return store.has(key) ? store.get(key) : null;
    },
    setItem(key, value) {
      store.set(key, String(value));
    },
    removeItem(key) {
      store.delete(key);
    },
  };
}

test('isPlantNameIdentified detects identified vs unknown plant names', () => {
  assert.equal(isPlantNameIdentified('Tomato'), true);
  assert.equal(isPlantNameIdentified('ಟೊಮೇಟೊ (Tomato)'), true);
  assert.equal(isPlantNameIdentified(''), false);
  assert.equal(isPlantNameIdentified('Unknown plant'), false);
  assert.equal(isPlantNameIdentified('Unidentified'), false);
});

test('scanHistoryStorage saves, sorts, loads, and deletes scans on-device', async () => {
  const localStorage = createMemoryStorage();

  const initial = await loadScanHistory({ indexedDB: null, localStorage });
  assert.deepEqual(initial, []);

  const olderAnalysis = getDemoAnalysisForInput({
    sampleId: 'early-blight',
    fileName: 'tomato-leaf-sample.jpg',
    language: 'en',
  });
  const newerAnalysis = {
    ...getDemoAnalysisForInput({
      sampleId: 'healthy',
      fileName: 'garden-leaf.jpg',
      language: 'kn',
    }),
    plantName: 'Unknown plant',
    confidence: 91,
  };

  const olderEntry = createScanHistoryEntry({
    id: 'scan-older',
    analysisResult: olderAnalysis,
    photoDataUrl: 'data:image/jpeg;base64,OLD',
    thumbnailDataUrl: 'data:image/jpeg;base64,OLD_THUMB',
    language: 'en',
    scannedAt: '2026-12-01T10:00:00.000Z',
  });
  const newerEntry = createScanHistoryEntry({
    id: 'scan-newer',
    analysisResult: newerAnalysis,
    photoDataUrl: 'data:image/jpeg;base64,NEW',
    thumbnailDataUrl: 'data:image/jpeg;base64,NEW_THUMB',
    language: 'kn',
    scannedAt: '2026-12-02T12:30:00.000Z',
  });

  await saveScanHistoryItem(olderEntry, { indexedDB: null, localStorage });
  const afterBoth = await saveScanHistoryItem(newerEntry, { indexedDB: null, localStorage });

  assert.equal(afterBoth.length, 2);
  assert.equal(afterBoth[0].id, 'scan-newer');
  assert.equal(afterBoth[0].plantName, '');
  assert.equal(afterBoth[0].confidence, 91);
  assert.equal(afterBoth[0].photoDataUrl, 'data:image/jpeg;base64,NEW');
  assert.equal(afterBoth[1].id, 'scan-older');
  assert.match(afterBoth[1].plantName, /Tomato/i);
  assert.ok(afterBoth[1].analysis.treatment.immediateSteps.length >= 2);

  const afterDelete = await deleteScanHistoryItem('scan-newer', { indexedDB: null, localStorage });
  assert.equal(afterDelete.length, 1);
  assert.equal(afterDelete[0].id, 'scan-older');

  const afterClear = await clearScanHistory({ indexedDB: null, localStorage });
  assert.deepEqual(afterClear, []);
  assert.deepEqual(await loadScanHistory({ indexedDB: null, localStorage }), []);
});

test('history translations clearly mark results as possible diagnoses in en and kn', () => {
  assert.match(TRANSLATIONS.en.history.disclaimerBanner, /possible diagnoses.*(never|not) confirmed/i);
  assert.match(TRANSLATIONS.en.history.possibleDiagnosisTag, /possible diagnosis.*not confirmed/i);
  assert.match(TRANSLATIONS.kn.history.disclaimerBanner, /ಸಂಭಾವ್ಯ/);
  assert.match(TRANSLATIONS.kn.history.possibleDiagnosisTag, /ಖಚಿತವಲ್ಲ/);
});

function makePixelBuffer(width, height, fillFn) {
  const buf = new Uint8ClampedArray(width * height * 4);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const [r, g, b] = fillFn(x, y);
      const idx = (y * width + x) * 4;
      buf[idx] = r;
      buf[idx + 1] = g;
      buf[idx + 2] = b;
      buf[idx + 3] = 255;
    }
  }
  return buf;
}

test('evaluateImageQualityFromPixels detects clear leaves vs screenshots, collages, and small leaves', () => {
  const w = 64;
  const h = 64;

  // Textured close-up botanical leaf image
  const leafPixels = makePixelBuffer(w, h, (x, y) => {
    const vein = (x + y) % 5 === 0 ? 22 : 0;
    return [46 + ((x * 3) % 18), 118 + vein, 44 + ((y * 2) % 14)];
  });
  const leafQuality = evaluateImageQualityFromPixels({
    pixels: leafPixels,
    width: w,
    height: h,
    naturalWidth: 800,
    naturalHeight: 600,
    fileName: 'tomato-leaf.jpg',
    language: 'en',
  });
  assert.equal(leafQuality.passed, true);
  assert.equal(leafQuality.likelyPlantOrLeaf, true);
  assert.equal(leafQuality.issueType, 'ok');
  assert.ok(leafQuality.score >= 70);

  // Screenshot / webpage image with flat white background and dark header band
  const screenshotPixels = makePixelBuffer(w, h, (x, y) => {
    if (y >= 8 && y <= 14) return [24, 34, 48];
    if (y >= 26 && y <= 29) return [226, 232, 240];
    return [248, 250, 252];
  });
  const screenshotQuality = evaluateImageQualityFromPixels({
    pixels: screenshotPixels,
    width: w,
    height: h,
    naturalWidth: 1280,
    naturalHeight: 800,
    fileName: 'Screenshot_2026.png',
    language: 'kn',
  });
  assert.equal(screenshotQuality.passed, false);
  assert.equal(screenshotQuality.issueType, 'screenshot');
  assert.match(screenshotQuality.reasons[0], /ಸ್ಕ್ರೀನ್‌ಶಾಟ್/);

  // Multi-panel collage with vertical and horizontal dividers
  const collagePixels = makePixelBuffer(w, h, (x, y) => {
    if (Math.abs(x - 32) <= 1 || Math.abs(y - 32) <= 1) return [255, 255, 255];
    if (x < 31 && y < 31) return [60 + (x % 7), 125 + (y % 9), 55];
    return [200, 195, 190];
  });
  const collageQuality = evaluateImageQualityFromPixels({
    pixels: collagePixels,
    width: w,
    height: h,
    naturalWidth: 800,
    naturalHeight: 800,
    fileName: 'leaves.jpg',
  });
  assert.equal(collageQuality.passed, false);
  assert.equal(collageQuality.issueType, 'collage');

  // Small distant leaf off-center on textured patio/soil
  const smallLeafPixels = makePixelBuffer(w, h, (x, y) => {
    const inLeaf = x >= 2 && x <= 18 && y >= 2 && y <= 16;
    if (inLeaf) return [52 + (x % 5), 130 + (y % 7), 48];
    const grain = (x * 17 + y * 23) % 28;
    return [165 + grain, 165 + grain, 168 + grain];
  });
  const smallLeafQuality = evaluateImageQualityFromPixels({
    pixels: smallLeafPixels,
    width: w,
    height: h,
    naturalWidth: 1000,
    naturalHeight: 800,
    fileName: 'patio.jpg',
  });
  assert.equal(smallLeafQuality.passed, false);
  assert.equal(smallLeafQuality.issueType, 'small_leaf');

  // Failed quality result must keep diseaseConfidence null and omit diagnosis/treatment
  const failureResult = buildQualityFailureResult({
    quality: smallLeafQuality,
    fileName: 'patio.jpg',
    language: 'en',
  });
  assert.equal(failureResult.isClearImage, false);
  assert.equal(failureResult.possibleDisease, null);
  assert.equal(failureResult.diseaseConfidence, null);
  assert.equal(failureResult.treatment, null);
  assert.deepEqual(failureResult.symptoms, []);
  assert.equal(failureResult.imageQuality.score, smallLeafQuality.score);
});

test('cropGuideBuilder searches verified crops in English & Kannada and evaluates soil checks', () => {
  const all = getAllCropGuides();
  assert.equal(all.length, 37);

  const knSearch = searchCropGuides('ಟೊಮೇಟೊ', 'kn');
  assert.ok(knSearch.some((c) => c.id === 'tomato'));
  assert.match(getLocalizedCropName('Tomato', 'kn'), /ಟೊಮೇಟೊ/);

  const missingSearch = searchCropGuides('NonExistentUnicornPlant', 'en');
  assert.deepEqual(missingSearch, []);

  const tomatoGuide = buildCropGuideDetails({
    crop: knSearch[0],
    location: 'Bengaluru',
    environment: 'container_raised',
    language: 'en',
  });
  assert.equal(tomatoGuide.sources.cropLibrary, 'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution');
  assert.ok(tomatoGuide.problems.length >= 2);
  assert.ok(tomatoGuide.soilChecks.length >= 3);
  assert.ok(tomatoGuide.monitoring.whatToPhotograph.length >= 1);
  assert.equal(tomatoGuide.environmentNotes.length, 2);
});

test('buildTreatmentAndCarePlan surfaces verified crop guidance and hides products when uncertain', () => {
  const uncertainPlan = buildTreatmentAndCarePlan({
    result: {
      isClearImage: true,
      plantName: 'Tomato (visual estimate)',
      possibleDisease: 'Possible Leaf Spot / Necrotic Blight (pattern)',
      diseaseConfidence: 42,
      statusTone: 'warning',
      treatment: {
        immediateSteps: ['Prune badly damaged lower leaves cleanly.'],
        lowRiskOptions: ['Water at soil level in the morning.'],
        productOptions: [{ category: 'Unverified spray should be withheld' }],
      },
      kaggleGrounding: { matched: false },
    },
    language: 'en',
  });

  assert.equal(uncertainPlan.isUncertainResult, true);
  assert.equal(uncertainPlan.hasVerifiedTreatment, false);
  assert.equal(uncertainPlan.showVerifiedProducts, false);
  assert.equal(uncertainPlan.cropGuidance.matched, true);
  assert.match(uncertainPlan.cropGuidance.cropName, /Tomato/i);
  assert.ok(uncertainPlan.cropGuidance.tips.length >= 1);
  assert.ok(uncertainPlan.generalCareFallback.length >= 3);

  const verifiedPlanKn = buildTreatmentAndCarePlan({
    result: {
      isClearImage: true,
      plantName: 'ಟೊಮೇಟೊ (Tomato)',
      possibleDisease: 'Early blight',
      diseaseConfidence: 82,
      statusTone: 'warning',
      hasVerifiedTreatment: true,
      treatment: {
        productOptions: [{ category: 'Copper / bio-control reference' }],
      },
      kaggleGrounding: {
        matched: true,
        sourceDataset: 'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution',
      },
    },
    plantType: 'Tomato',
    language: 'kn',
  });

  assert.equal(verifiedPlanKn.isUncertainResult, false);
  assert.equal(verifiedPlanKn.hasVerifiedTreatment, true);
  assert.equal(verifiedPlanKn.showVerifiedProducts, true);
  assert.match(verifiedPlanKn.cropGuidance.cropName, /ಟೊಮೇಟೊ/);
});

test('fieldTrackerStorage manages private on-device fields, linked checks, observations, and monitoring reminders', async () => {
  assert.throws(() => createFieldRecord({ name: 'Plot A', crop: '' }), /required/i);

  const memStorage = createMemoryStorage();
  const field = createFieldRecord({
    id: 'field-north',
    name: 'North Plot',
    crop: 'Tomato',
    plantingDate: '2026-11-20',
    location: 'Mandya',
    now: '2026-12-04T00:00:00.000Z',
  });

  let fields = await persistTrackedFields([field], memStorage);
  assert.equal(fields.length, 1);

  fields = attachCheckRecordToField(fields, {
    fieldId: 'field-north',
    entryType: 'plant_scan',
    payload: {
      analyzedFileName: 'tomato-1.jpg',
      plantName: 'Tomato',
      possibleDisease: 'Early blight (possible diagnosis)',
      confidence: 74,
      statusTone: 'warning',
      summary: 'Visual estimate only.',
    },
    recordedAt: '2026-12-03T10:00:00.000Z',
  });

  fields = attachCheckRecordToField(fields, {
    fieldId: 'field-north',
    entryType: 'soil_check',
    payload: {
      crop: 'Tomato',
      summary: 'User-entered pH and moisture check.',
      needsLabTestNotice: false,
      parameters: [{ id: 'ph', label: 'Soil pH', valueText: '6.4 pH', sourceTag: 'user-entered', status: 'optimal' }],
    },
    recordedAt: '2026-12-03T12:00:00.000Z',
  });

  fields = appendObservationToField(fields, {
    fieldId: 'field-north',
    firstAppeared: '2 days ago',
    spreadStatus: 'spreading',
    note: 'Brown spots appearing on second lower plant.',
    recordedAt: '2026-12-03T15:00:00.000Z',
  });

  await persistTrackedFields(fields, memStorage);
  const reloaded = await loadTrackedFields(memStorage);
  assert.equal(reloaded[0].records.length, 2);
  assert.equal(reloaded[0].observations.length, 1);
  assert.equal(reloaded[0].observations[0].spreadStatus, 'spreading');

  const enMonitor = buildFieldMonitoringReminders(reloaded[0], {
    now: new Date('2026-12-04T00:00:00.000Z'),
    language: 'en',
  });
  assert.equal(enMonitor.cropAgeDays, 14);
  assert.ok(enMonitor.reminders.some((r) => r.id === 'spreading-followup'));
  assert.match(enMonitor.disclaimer, /not disease treatments/i);

  const knMonitor = buildFieldMonitoringReminders(reloaded[0], {
    now: new Date('2026-12-04T00:00:00.000Z'),
    language: 'kn',
  });
  assert.match(knMonitor.disclaimer, /ರೋಗ ಚಿಕಿತ್ಸೆ.*ವೇಳಾಪಟ್ಟಿಯಲ್ಲ/);
});

test('plantStressFingerprint extracts consistent metrics, withholds unclear photos, and compares same plant scans', () => {
  // 1. Unclear dark / non-leaf photo -> status unavailable & null features
  const darkPixels = makePixelBuffer(64, 64, () => [10, 10, 10]);
  const darkFp = computeStressFingerprintFromPixels({
    pixels: darkPixels,
    width: 64,
    height: 64,
    naturalWidth: 256,
    naturalHeight: 256,
  });
  assert.equal(darkFp.featureVersion, AGROSIGNAL_FEATURE_VERSION);
  assert.equal(darkFp.status, 'unavailable');
  assert.equal(darkFp.quality.leafDetected, false);
  assert.equal(darkFp.features.greenRatio, null);
  assert.equal(darkFp.features.lesionAreaRatio, null);
  assert.equal(darkFp.features.edgeIrregularity, null);

  // 2. Centered healthy leaf inside neutral soil/table margin (bounded leaf -> edgeIrregularity measurable)
  const healthyCentered = makePixelBuffer(64, 64, (x, y) => {
    const insideLeaf = x >= 12 && x <= 52 && y >= 10 && y <= 54;
    if (!insideLeaf) {
      return (x + y) % 2 === 0 ? [190, 185, 175] : [172, 168, 160];
    }
    return (x * 3 + y * 5) % 4 === 0 ? [48, 128, 42] : [68, 156, 56];
  });
  const baselineFp = computeStressFingerprintFromPixels({
    pixels: healthyCentered,
    width: 64,
    height: 64,
    naturalWidth: 400,
    naturalHeight: 400,
  });
  assert.equal(baselineFp.status, 'available');
  assert.equal(baselineFp.quality.leafDetected, true);
  assert.equal(baselineFp.quality.lightingStatus, 'acceptable');
  assert.ok(baselineFp.features.greenRatio >= 0.9);
  assert.ok(baselineFp.features.leafAreaRatio > 0.35 && baselineFp.features.leafAreaRatio < 0.7);
  assert.notEqual(baselineFp.features.edgeIrregularity, null);

  // 3. Same plant on later day with brown + yellow lesions in leaf interior
  const stressedCentered = makePixelBuffer(64, 64, (x, y) => {
    const insideLeaf = x >= 12 && x <= 52 && y >= 10 && y <= 54;
    if (!insideLeaf) {
      return (x + y) % 2 === 0 ? [190, 185, 175] : [172, 168, 160];
    }
    if (x >= 22 && x <= 32 && y >= 22 && y <= 32) {
      return [112, 74, 42]; // necrotic brown lesion inside leaf
    }
    if (x >= 33 && x <= 40 && y >= 24 && y <= 34) {
      return [210, 185, 48]; // yellowing halo inside leaf
    }
    return (x * 3 + y * 5) % 4 === 0 ? [48, 128, 42] : [68, 156, 56];
  });
  const laterFp = computeStressFingerprintFromPixels({
    pixels: stressedCentered,
    width: 64,
    height: 64,
    naturalWidth: 400,
    naturalHeight: 400,
  });
  assert.equal(laterFp.status, 'available');
  assert.ok(laterFp.features.brownRatio > baselineFp.features.brownRatio);
  assert.ok(laterFp.features.yellowRatio > baselineFp.features.yellowRatio);
  assert.ok(laterFp.features.lesionAreaRatio > baselineFp.features.lesionAreaRatio);

  // 4. Full-frame green surface touching all borders -> edgeIrregularity withheld (null)
  const fullFrame = makePixelBuffer(64, 64, (x, y) =>
    (x + y) % 2 === 0 ? [45, 130, 40] : [75, 165, 58]
  );
  const fullFp = computeStressFingerprintFromPixels({
    pixels: fullFrame,
    width: 64,
    height: 64,
    naturalWidth: 400,
    naturalHeight: 400,
  });
  assert.equal(fullFp.status, 'available');
  assert.equal(fullFp.features.edgeIrregularity, null);

  // 5. Same-plant matching & comparison direction
  const scans = [
    createScanHistoryEntry({
      id: 'scan-day1',
      plantIdentifier: 'North Plot Tomato #1',
      analysisResult: { plantName: 'Tomato', possibleDisease: 'Healthy', confidence: 90, stressFingerprint: baselineFp },
      scannedAt: '2026-12-01T09:00:00.000Z',
    }),
    createScanHistoryEntry({
      id: 'scan-other-plant',
      plantIdentifier: 'South Plot Cucumber',
      analysisResult: { plantName: 'Cucumber', possibleDisease: 'Healthy', confidence: 88, stressFingerprint: fullFp },
      scannedAt: '2026-12-02T09:00:00.000Z',
    }),
  ];

  const matched = findComparableScans({
    currentScanId: 'scan-day5',
    plantIdentifier: 'North Plot Tomato #1',
    scans,
  });
  assert.equal(matched.length, 1);
  assert.equal(matched[0].id, 'scan-day1');

  const cmp = compareStressFingerprints(laterFp, baselineFp);
  assert.equal(cmp.comparable, true);
  assert.equal(cmp.versionMatch, true);
  assert.equal(cmp.deltas.find((d) => d.key === 'brownRatio').direction, 'increased');
  assert.equal(cmp.deltas.find((d) => d.key === 'greenRatio').direction, 'decreased');
});
