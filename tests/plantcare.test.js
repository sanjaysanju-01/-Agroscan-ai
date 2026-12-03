import test from 'node:test';
import assert from 'node:assert/strict';
import { formatFileSize, MAX_FILE_SIZE_BYTES, validatePlantImageFile } from '../src/utils/fileValidation.js';
import { getDemoAnalysisForInput } from '../src/data/demoResults.js';
import {
  getFriendlyCameraError,
  getNextFacingMode,
  isCameraApiSupported,
} from '../src/utils/cameraSupport.js';
import { buildContextualGuidance } from '../src/utils/treatmentGuidance.js';
import {
  getFriendlySpeechError,
  getSpeechLocale,
  isSpeechRecognitionSupported,
  isSpeechSynthesisSupported,
} from '../src/utils/voiceSupport.js';
import { TRANSLATIONS } from '../src/i18n/translations.js';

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
