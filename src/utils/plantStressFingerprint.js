/**
 * Experimental "AgroSignal AI Plant Stress Fingerprint" (v1.0).
 *
 * Extracts deterministic, interpretable visual-indicator vectors strictly from
 * pixels inside the detected leaf foreground region, keeping photo-quality
 * metrics separated from plant-stress features and returning `null` whenever
 * an indicator cannot be reliably measured (never inventing numbers).
 *
 * Scientific honesty & limits:
 * - Experimental visual indicators only — NOT a medical/physiological diagnosis.
 * - Cannot infer soil moisture, pH, nutrients, or confirm disease from a photo.
 * - Lighting, camera white-balance, leaf angle, species, and background affect values.
 */

import { evaluateImageQualityFromPixels } from './imageQualityCheck.js';

export const AGROSIGNAL_FEATURE_VERSION = '1.0';

export const STRESS_FEATURE_SPECS = [
  {
    key: 'greenRatio',
    min: 0,
    max: 1,
    format: 'percent',
  },
  {
    key: 'yellowRatio',
    min: 0,
    max: 1,
    format: 'percent',
  },
  {
    key: 'brownRatio',
    min: 0,
    max: 1,
    format: 'percent',
  },
  {
    key: 'lesionAreaRatio',
    min: 0,
    max: 1,
    format: 'percent',
  },
  {
    key: 'leafAreaRatio',
    min: 0,
    max: 1,
    format: 'percent',
  },
  {
    key: 'textureVariation',
    min: 0,
    max: 1,
    format: 'decimal',
  },
  {
    key: 'edgeIrregularity',
    min: 0,
    max: 1,
    format: 'decimal',
  },
];

function emptyFeatures() {
  return {
    greenRatio: null,
    yellowRatio: null,
    brownRatio: null,
    lesionAreaRatio: null,
    leafAreaRatio: null,
    textureVariation: null,
    edgeIrregularity: null,
  };
}

function round3(value) {
  return Math.round(value * 1000) / 1000;
}

function clamp01(value) {
  return Math.max(0, Math.min(1, value));
}

export function createUnavailableFingerprint({
  reason = 'unclear_photo',
  leafDetected = false,
  blurScore = 0,
  lightingStatus = 'acceptable',
} = {}) {
  return {
    featureVersion: AGROSIGNAL_FEATURE_VERSION,
    status: 'unavailable',
    reason,
    features: emptyFeatures(),
    quality: {
      leafDetected: Boolean(leafDetected),
      blurScore: Number.isFinite(Number(blurScore)) ? Math.round(Number(blurScore) * 100) / 100 : 0,
      lightingStatus: lightingStatus || 'acceptable',
    },
  };
}

/**
 * Pure pixel-level Stress Fingerprint extractor (tested in Node and called in browser canvas).
 * Keeps image quality metrics completely separate from stress feature vector values.
 */
export function computeStressFingerprintFromPixels({
  pixels,
  width,
  height,
  naturalWidth = width,
  naturalHeight = height,
  fileName = '',
  source = 'upload',
} = {}) {
  if (!pixels || width < 8 || height < 8) {
    return createUnavailableFingerprint({ reason: 'unclear_photo', leafDetected: false, blurScore: 0 });
  }

  const qualityCheck = evaluateImageQualityFromPixels({
    pixels,
    width,
    height,
    naturalWidth,
    naturalHeight,
    fileName,
    source,
    language: 'en',
  });

  const qMetrics = qualityCheck.metrics || {};
  const meanLum = Number(qMetrics.meanLuminance ?? 0);
  const blurScore = Number(qMetrics.sharpness ?? 0);
  const lightingStatus =
    meanLum < 28 ? 'too_dark' : meanLum > 238 ? 'too_bright' : 'acceptable';

  const leafDetected =
    Boolean(qualityCheck.likelyPlantOrLeaf) && Number(qMetrics.plantCoverage ?? 0) >= 0.08;

  if (!qualityCheck.passed || !leafDetected || lightingStatus !== 'acceptable' || blurScore < 14) {
    let reason = 'unclear_photo';
    if (!leafDetected) reason = 'no_leaf_detected';
    else if (lightingStatus !== 'acceptable') reason = 'poor_lighting';
    else if (blurScore < 14) reason = 'blurry_photo';

    return createUnavailableFingerprint({
      reason,
      leafDetected,
      blurScore,
      lightingStatus,
    });
  }

  const totalPixels = width * height;
  const greenMask = new Uint8Array(totalPixels);
  const lumGrid = new Float32Array(totalPixels);
  const deltaGrid = new Float32Array(totalPixels);
  const rGrid = new Float32Array(totalPixels);
  const gGrid = new Float32Array(totalPixels);
  const bGrid = new Float32Array(totalPixels);

  let greenSeeds = 0;

  for (let i = 0; i < totalPixels; i++) {
    const idx = i * 4;
    const r = pixels[idx];
    const g = pixels[idx + 1];
    const b = pixels[idx + 2];
    const maxC = Math.max(r, g, b);
    const minC = Math.min(r, g, b);
    const delta = maxC - minC;
    const lum = 0.299 * r + 0.587 * g + 0.114 * b;

    rGrid[i] = r;
    gGrid[i] = g;
    bGrid[i] = b;
    deltaGrid[i] = delta;
    lumGrid[i] = lum;

    if (g >= r * 0.96 && g >= b * 1.06 && delta >= 12 && lum >= 22 && lum <= 236) {
      greenMask[i] = 1;
      greenSeeds++;
    }
  }

  if (greenSeeds < Math.max(24, Math.floor(totalPixels * 0.025))) {
    return createUnavailableFingerprint({
      reason: 'no_leaf_detected',
      leafDetected: false,
      blurScore,
      lightingStatus,
    });
  }

  // Compute directional leaf interior enclosure so surrounding soil/table is excluded
  const leafInterior = new Uint8Array(totalPixels);
  const fromLeft = new Uint8Array(totalPixels);
  const fromRight = new Uint8Array(totalPixels);
  const fromTop = new Uint8Array(totalPixels);
  const fromBottom = new Uint8Array(totalPixels);

  for (let y = 0; y < height; y++) {
    let seenL = 0;
    for (let x = 0; x < width; x++) {
      const p = y * width + x;
      if (greenMask[p]) seenL = 1;
      fromLeft[p] = seenL;
    }
    let seenR = 0;
    for (let x = width - 1; x >= 0; x--) {
      const p = y * width + x;
      if (greenMask[p]) seenR = 1;
      fromRight[p] = seenR;
    }
  }

  for (let x = 0; x < width; x++) {
    let seenT = 0;
    for (let y = 0; y < height; y++) {
      const p = y * width + x;
      if (greenMask[p]) seenT = 1;
      fromTop[p] = seenT;
    }
    let seenB = 0;
    for (let y = height - 1; y >= 0; y--) {
      const p = y * width + x;
      if (greenMask[p]) seenB = 1;
      fromBottom[p] = seenB;
    }
  }

  const nearGreen = new Uint8Array(totalPixels);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const p = y * width + x;
      if (fromLeft[p] && fromRight[p] && fromTop[p] && fromBottom[p]) {
        leafInterior[p] = 1;
      }
      if (greenMask[p]) {
        for (let dy = -2; dy <= 2; dy++) {
          const ny = y + dy;
          if (ny < 0 || ny >= height) continue;
          for (let dx = -2; dx <= 2; dx++) {
            const nx = x + dx;
            if (nx >= 0 && nx < width) {
              nearGreen[ny * width + nx] = 1;
            }
          }
        }
      }
    }
  }

  const leafMask = new Uint8Array(totalPixels);
  let leafTotal = 0;
  let greenCount = 0;
  let brownCount = 0;
  let yellowCount = 0;
  let powderyCount = 0;

  for (let i = 0; i < totalPixels; i++) {
    const r = rGrid[i];
    const g = gGrid[i];
    const b = bGrid[i];
    const delta = deltaGrid[i];
    const lum = lumGrid[i];
    const enclosed = leafInterior[i] || nearGreen[i];

    if (greenMask[i]) {
      leafMask[i] = 1;
      leafTotal++;
      greenCount++;
      continue;
    }

    if (!enclosed) continue;

    const isYellow =
      r >= 105 &&
      g >= 98 &&
      g >= r * 0.78 &&
      lum >= 105 &&
      b < Math.min(r, g) * 0.72 &&
      r - b >= 34;
    if (isYellow) {
      leafMask[i] = 1;
      leafTotal++;
      yellowCount++;
      continue;
    }

    const isBrown =
      (r >= g * 1.03 && r >= b * 1.12 && lum >= 20 && lum <= 178 && delta >= 12) ||
      (leafInterior[i] && lum >= 14 && lum < 58);

    if (isBrown) {
      leafMask[i] = 1;
      leafTotal++;
      brownCount++;
      continue;
    }

    const isPowdery = leafInterior[i] && lum >= 120 && delta <= 32;
    if (isPowdery) {
      leafMask[i] = 1;
      leafTotal++;
      powderyCount++;
    }
  }

  if (leafTotal < Math.max(40, Math.floor(totalPixels * 0.04))) {
    return createUnavailableFingerprint({
      reason: 'no_leaf_detected',
      leafDetected: false,
      blurScore,
      lightingStatus,
    });
  }

  // Texture variation: normalized std-dev of local gradient magnitude inside leaf mask
  const grads = [];
  let gradSum = 0;
  for (let y = 1; y < height - 1; y++) {
    for (let x = 1; x < width - 1; x++) {
      const p = y * width + x;
      if (!leafMask[p]) continue;
      const gx = Math.abs(lumGrid[p + 1] - lumGrid[p - 1]);
      const gy = Math.abs(lumGrid[p + width] - lumGrid[p - width]);
      const mag = 0.5 * (gx + gy);
      grads.push(mag);
      gradSum += mag;
    }
  }

  let textureVariation = 0;
  if (grads.length > 0) {
    const meanGrad = gradSum / grads.length;
    let sqDiff = 0;
    for (let i = 0; i < grads.length; i++) {
      const d = grads[i] - meanGrad;
      sqDiff += d * d;
    }
    const stdGrad = Math.sqrt(sqDiff / grads.length);
    textureVariation = round3(clamp01(stdGrad / 28));
  }

  // Edge irregularity: calculated ONLY when leaf has >= 120 px and doesn't saturate frame borders
  let perimeter = 0;
  let borderLeafCount = 0;
  const frameBorderCount = 2 * width + 2 * Math.max(0, height - 2);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const p = y * width + x;
      if (!leafMask[p]) continue;
      const onBorder = x === 0 || y === 0 || x === width - 1 || y === height - 1;
      if (onBorder) {
        borderLeafCount++;
      } else if (
        !leafMask[p - 1] ||
        !leafMask[p + 1] ||
        !leafMask[p - width] ||
        !leafMask[p + width]
      ) {
        perimeter++;
      }
    }
  }

  let edgeIrregularity = null;
  const borderCoverage = frameBorderCount > 0 ? borderLeafCount / frameBorderCount : 1;
  if (leafTotal >= 120 && borderCoverage < 0.5 && perimeter > 0) {
    const circlePerimeter = 2 * Math.sqrt(Math.PI * leafTotal);
    const isoRatio = perimeter / Math.max(1, circlePerimeter);
    edgeIrregularity = round3(clamp01((isoRatio - 1.0) / 3.5));
  }

  const greenRatio = round3(clamp01(greenCount / leafTotal));
  const yellowRatio = round3(clamp01(yellowCount / leafTotal));
  const brownRatio = round3(clamp01(brownCount / leafTotal));
  const whiteRatio = powderyCount / leafTotal;
  const lesionAreaRatio = round3(clamp01(brownCount / leafTotal + (yellowCount / leafTotal) * 0.7 + whiteRatio));
  const leafAreaRatio = round3(clamp01(leafTotal / totalPixels));

  return {
    featureVersion: AGROSIGNAL_FEATURE_VERSION,
    status: 'available',
    reason: '',
    features: {
      greenRatio,
      yellowRatio,
      brownRatio,
      lesionAreaRatio,
      leafAreaRatio,
      textureVariation,
      edgeIrregularity,
    },
    quality: {
      leafDetected: true,
      blurScore: Math.round(blurScore * 100) / 100,
      lightingStatus,
    },
  };
}

/**
 * Loads the selected image onto a 128x128 browser canvas and extracts its Stress Fingerprint.
 */
export async function extractStressFingerprintInBrowser(selectedImage) {
  if (!selectedImage?.previewUrl || typeof document === 'undefined' || typeof Image === 'undefined') {
    return createUnavailableFingerprint({ reason: 'unclear_photo', leafDetected: false });
  }

  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      try {
        const naturalWidth = img.naturalWidth || img.width || 0;
        const naturalHeight = img.naturalHeight || img.height || 0;
        const sampleSize = 128;
        const scale = Math.min(1, sampleSize / Math.max(naturalWidth, naturalHeight, 1));
        const width = Math.max(8, Math.round(naturalWidth * scale));
        const height = Math.max(8, Math.round(naturalHeight * scale));

        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(createUnavailableFingerprint({ reason: 'canvas_unavailable', leafDetected: false }));
          return;
        }
        ctx.drawImage(img, 0, 0, width, height);
        const imageData = ctx.getImageData(0, 0, width, height);
        resolve(
          computeStressFingerprintFromPixels({
            pixels: imageData.data,
            width,
            height,
            naturalWidth,
            naturalHeight,
            fileName: selectedImage.fileName || '',
            source: selectedImage.source || 'upload',
          })
        );
      } catch {
        resolve(createUnavailableFingerprint({ reason: 'extraction_error', leafDetected: false }));
      }
    };
    img.onerror = () => {
      resolve(createUnavailableFingerprint({ reason: 'image_load_error', leafDetected: false }));
    };
    img.src = selectedImage.previewUrl;
  });
}

/**
 * Normalizes any serialized fingerprint object strictly, ensuring no fake values leak through.
 */
export function normalizeStressFingerprint(raw) {
  if (!raw || typeof raw !== 'object') return null;

  const featureVersion = String(raw.featureVersion || AGROSIGNAL_FEATURE_VERSION);
  const status = raw.status === 'available' ? 'available' : 'unavailable';
  const rawQuality = raw.quality && typeof raw.quality === 'object' ? raw.quality : {};
  const quality = {
    leafDetected: Boolean(rawQuality.leafDetected),
    blurScore: Number.isFinite(Number(rawQuality.blurScore))
      ? Math.round(Number(rawQuality.blurScore) * 100) / 100
      : 0,
    lightingStatus:
      rawQuality.lightingStatus === 'too_dark' || rawQuality.lightingStatus === 'too_bright'
        ? rawQuality.lightingStatus
        : 'acceptable',
  };

  if (status !== 'available' || !quality.leafDetected) {
    return {
      featureVersion,
      status: 'unavailable',
      reason: String(raw.reason || 'unclear_photo'),
      features: emptyFeatures(),
      quality,
    };
  }

  const rawFeat = raw.features && typeof raw.features === 'object' ? raw.features : {};
  const features = {};
  for (const spec of STRESS_FEATURE_SPECS) {
    const val = rawFeat[spec.key];
    features[spec.key] =
      val !== null && val !== undefined && Number.isFinite(Number(val))
        ? round3(clamp01(Number(val)))
        : null;
  }

  return {
    featureVersion,
    status: 'available',
    reason: '',
    features,
    quality,
  };
}

/**
 * Finds earlier scans from history that belong to the same plant/field identifier
 * and have an available Stress Fingerprint.
 */
export function findComparableScans({
  currentScanId = '',
  plantIdentifier = '',
  fieldId = '',
  scans = [],
} = {}) {
  if (!Array.isArray(scans)) return [];
  const normPlant = String(plantIdentifier || '').trim().toLowerCase();
  const normField = String(fieldId || '').trim();

  if (!normPlant && !normField) return [];

  return scans.filter((scan) => {
    if (!scan || scan.id === currentScanId) return false;
    const fp = scan.stressFingerprint || scan.analysis?.stressFingerprint;
    if (!fp || fp.status !== 'available') return false;

    const scanPlant = String(
      scan.plantIdentifier || scan.plantName || scan.analysis?.plantName || ''
    )
      .trim()
      .toLowerCase();
    const scanField = String(scan.fieldId || '').trim();

    if (normField && scanField && scanField === normField) return true;
    if (normPlant && scanPlant && scanPlant === normPlant) return true;
    return false;
  });
}

/**
 * Computes numeric deltas between current and previous valid fingerprints.
 * Reports only direction ("increased" | "decreased" | "unchanged" | "not_comparable") —
 * never infers plant recovery or disease progression from isolated metrics.
 */
export function compareStressFingerprints(currentFp, previousFp) {
  const curr = normalizeStressFingerprint(currentFp);
  const prev = normalizeStressFingerprint(previousFp);

  if (!curr || !prev || curr.status !== 'available' || prev.status !== 'available') {
    return {
      comparable: false,
      reason: 'unavailable',
      versionMatch: false,
      deltas: [],
    };
  }

  const versionMatch = curr.featureVersion === prev.featureVersion;
  const deltas = STRESS_FEATURE_SPECS.map((spec) => {
    const currVal = curr.features[spec.key];
    const prevVal = prev.features[spec.key];
    if (currVal === null || prevVal === null) {
      return {
        key: spec.key,
        previousValue: prevVal,
        currentValue: currVal,
        delta: null,
        direction: 'not_comparable',
      };
    }

    const delta = round3(currVal - prevVal);
    const direction =
      Math.abs(delta) < 0.005 ? 'unchanged' : delta > 0 ? 'increased' : 'decreased';
    return {
      key: spec.key,
      previousValue: prevVal,
      currentValue: currVal,
      delta,
      direction,
    };
  });

  return {
    comparable: true,
    reason: '',
    versionMatch,
    deltas,
  };
}
