/**
 * Client-side pre-analysis photo quality and plant/leaf likelihood checks.
 * Keeps image-quality assessment completely separate from disease confidence.
 */

const SCREENSHOT_NAME_RE = /(screenshot|screen[\s_-]?shot|screen[\s_-]?cap|screen[\s_-]?rec|webpage|browser|capture|snip)/i;
const COLLAGE_NAME_RE = /(collage|photo[\s_-]?grid|grid[\s_-]?pic|split[\s_-]?pic|layout)/i;

function getQualityStrings(language = 'en') {
  const isKn = language === 'kn';
  return {
    goodLabel: isKn ? 'ಉತ್ತಮ ಫೋಟೋ ಗುಣಮಟ್ಟ' : 'Good photo quality',
    needsImprovementLabel: isKn ? 'ಸುಧಾರಣೆ ಅಗತ್ಯವಿದೆ' : 'Needs improvement',
    goodReason: isKn
      ? 'ಹತ್ತಿರದ ಸಸ್ಯದ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸುತ್ತಿದೆ.'
      : 'Close-up leaf details look clear enough for visual screening.',
    screenshotReason: isKn
      ? 'ಈ ಚಿತ್ರವು ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ವೆಬ್‌ಪುಟದಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು ಪರದೆಯ ಚಿತ್ರದ ಬದಲು ನೈಜ ಸಸ್ಯದ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
      : 'This image appears to be a screenshot or webpage rather than a direct plant photo. Please upload a close-up photo of the actual plant.',
    collageReason: isKn
      ? 'ಈ ಚಿತ್ರವು ಹಲವು ಫೋಟೋಗಳ ಕೊಲಾಜ್ ಅಥವಾ ಗ್ರಿಡ್‌ನಂತೆ ಕಾಣುತ್ತಿದೆ. ದಯವಿಟ್ಟು 1–2 ಎಲೆಗಳ ಒಂದೇ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಅಥವಾ ಒಂದು ಎಲೆಯನ್ನು ಮಾತ್ರ ಕ್ರಾಪ್ ಮಾಡಿ.'
      : 'This image appears to be a photo collage or multi-panel grid. Please upload a single close-up photo of the actual plant or crop down to one leaf.',
    smallLeafReason: isKn
      ? 'ಚಿತ್ರದಲ್ಲಿ ಎಲೆ ತುಂಬಾ ಚಿಕ್ಕದಾಗಿ ಅಥವಾ ದೂರದಲ್ಲಿದೆ. ಎಲೆಯ ಭಾಗವನ್ನು ಹತ್ತಿರಕ್ಕೆ ಕ್ರಾಪ್ ಮಾಡಿ ಅಥವಾ ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
      : 'The leaf appears very small or far away in the frame. Crop closer around 1–2 leaves or upload a close-up photo of the actual plant.',
    notPlantReason: isKn
      ? 'ಈ ಚಿತ್ರದಲ್ಲಿ ಸಸ್ಯ ಅಥವಾ ಎಲೆ ಸ್ಪಷ್ಟವಾಗಿ ಕಂಡುಬರುತ್ತಿಲ್ಲ. ದಯವಿಟ್ಟು ನೈಜ ಸಸ್ಯದ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
      : 'This image does not clearly show a plant or leaf. Please upload a clear close-up photo of the actual plant.',
    blurryReason: isKn
      ? 'ಫೋಟೋ ತುಂಬಾ ಮಸುಕಾಗಿದೆ ಅಥವಾ ವಿವರಗಳು ಕಡಿಮೆಯಾಗಿವೆ. ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಕ್ಯಾಮೆರಾ ಸ್ಥಿರವಾಗಿ ಹಿಡಿದು ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
      : 'The photo appears too blurry or low-resolution to see leaf spots clearly. Retake in bright daylight and hold steady.',
    lightingReason: isKn
      ? 'ಚಿತ್ರವು ತುಂಬಾ ಕತ್ತಲೆಯಾಗಿದೆ ಅಥವಾ ಅತಿಯಾದ ಬೆಳಕಿನಿಂದ ಮಸುಕಾಗಿದೆ. ನೇರ ಬಿಸಿಲಲ್ಲದ ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
      : 'The photo is too dark or overexposed to read leaf texture reliably. Take a photo in natural daylight.',
  };
}

function isBotanicalColor(r, g, b) {
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const delta = max - min;
  const lum = 0.299 * r + 0.587 * g + 0.114 * b;

  if (lum < 18 || lum > 246) return false;

  // Exclude crisp neutral whites/grays/blacks typical of UI chrome and text pages
  if (delta < 12) return false;

  // Green foliage (healthy, pale, olive, yellow-green)
  if (g >= r * 0.94 && g >= b * 1.06 && delta >= 14) {
    return true;
  }

  // Yellowish / early chlorosis / sunny green foliage
  if (g >= 55 && r >= 55 && b < Math.min(r, g) * 0.85 && delta >= 22) {
    return true;
  }

  // Diseased brown / tan / rust spots within natural foliage brightness range
  if (r > g && g >= b && lum >= 30 && lum <= 185 && delta >= 18 && r - b >= 18) {
    return true;
  }

  return false;
}

/**
 * Pure pixel-level quality analyzer (tested directly in Node and used by browser canvas).
 * @param {{
 *   pixels: Uint8ClampedArray | number[],
 *   width: number,
 *   height: number,
 *   naturalWidth?: number,
 *   naturalHeight?: number,
 *   fileName?: string,
 *   source?: string,
 *   language?: 'en' | 'kn',
 * }} input
 */
export function evaluateImageQualityFromPixels({
  pixels,
  width,
  height,
  naturalWidth = width,
  naturalHeight = height,
  fileName = '',
  source = 'upload',
  language = 'en',
}) {
  const s = getQualityStrings(language);
  const totalPixels = Math.max(1, width * height);

  if (!pixels || width < 8 || height < 8 || naturalWidth < 80 || naturalHeight < 80) {
    return {
      passed: false,
      score: 18,
      label: s.needsImprovementLabel,
      likelyPlantOrLeaf: false,
      issueType: 'blurry',
      reasons: [s.blurryReason],
      metrics: {
        plantCoverage: 0,
        centerPlantCoverage: 0,
        sharpness: 0,
        meanLuminance: 0,
        flatUiRatio: 0,
        gridLineCount: 0,
      },
    };
  }

  let plantPixels = 0;
  let greenPixels = 0;
  let centerPixels = 0;
  let centerPlantPixels = 0;
  let lumSum = 0;
  let flatPairs = 0;
  let pairCount = 0;
  let gradSum = 0;
  let gradCount = 0;

  // Row/col uniformity tracking for straight UI bars and collage grid dividers
  const rowFlatCounts = new Int32Array(height);
  const colFlatCounts = new Int32Array(width);
  const rowMeanLum = new Float32Array(height);
  const colMeanLum = new Float32Array(width);

  const cxMin = Math.floor(width * 0.2);
  const cxMax = Math.ceil(width * 0.8);
  const cyMin = Math.floor(height * 0.2);
  const cyMax = Math.ceil(height * 0.8);

  const lumGrid = new Float32Array(totalPixels);

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const idx = (y * width + x) * 4;
      const r = pixels[idx];
      const g = pixels[idx + 1];
      const b = pixels[idx + 2];

      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      const pos = y * width + x;
      lumGrid[pos] = lum;
      lumSum += lum;
      rowMeanLum[y] += lum;
      colMeanLum[x] += lum;

      const isBotanical = isBotanicalColor(r, g, b);
      if (isBotanical) {
        plantPixels++;
        if (g >= r * 0.98 && g >= b * 1.08) {
          greenPixels++;
        }
      }

      const inCenter = x >= cxMin && x < cxMax && y >= cyMin && y < cyMax;
      if (inCenter) {
        centerPixels++;
        if (isBotanical) centerPlantPixels++;
      }

      if (x > 0) {
        const leftIdx = idx - 4;
        const diff =
          Math.abs(r - pixels[leftIdx]) +
          Math.abs(g - pixels[leftIdx + 1]) +
          Math.abs(b - pixels[leftIdx + 2]);
        pairCount++;
        if (diff <= 3) {
          flatPairs++;
          rowFlatCounts[y]++;
        }
        const dl = lum - lumGrid[pos - 1];
        gradSum += dl * dl;
        gradCount++;
      }

      if (y > 0) {
        const upIdx = idx - width * 4;
        const diffY =
          Math.abs(r - pixels[upIdx]) +
          Math.abs(g - pixels[upIdx + 1]) +
          Math.abs(b - pixels[upIdx + 2]);
        if (diffY <= 3) {
          colFlatCounts[x]++;
        }
        const dy = lum - lumGrid[pos - width];
        gradSum += dy * dy;
        gradCount++;
      }
    }
  }

  for (let y = 0; y < height; y++) rowMeanLum[y] /= width;
  for (let x = 0; x < width; x++) colMeanLum[x] /= height;

  // Detect solid uniform straight divider lines (interior bands, ignoring 2px edge)
  let uniformHorizLines = 0;
  let inFlatBand = false;
  for (let y = 3; y < height - 3; y++) {
    const isFlatRow = rowFlatCounts[y] / Math.max(1, width - 1) > 0.94;
    const differsFromNeighbor =
      Math.abs(rowMeanLum[y] - rowMeanLum[y - 2]) > 14 ||
      Math.abs(rowMeanLum[y] - rowMeanLum[y + 2]) > 14;
    if (isFlatRow && differsFromNeighbor) {
      if (!inFlatBand) {
        uniformHorizLines++;
        inFlatBand = true;
      }
    } else if (!isFlatRow) {
      inFlatBand = false;
    }
  }

  let uniformVertLines = 0;
  inFlatBand = false;
  for (let x = 3; x < width - 3; x++) {
    const isFlatCol = colFlatCounts[x] / Math.max(1, height - 1) > 0.94;
    const differsFromNeighbor =
      Math.abs(colMeanLum[x] - colMeanLum[x - 2]) > 14 ||
      Math.abs(colMeanLum[x] - colMeanLum[x + 2]) > 14;
    if (isFlatCol && differsFromNeighbor) {
      if (!inFlatBand) {
        uniformVertLines++;
        inFlatBand = true;
      }
    } else if (!isFlatCol) {
      inFlatBand = false;
    }
  }

  const plantCoverage = plantPixels / totalPixels;
  const greenCoverage = greenPixels / totalPixels;
  const centerPlantCoverage = centerPixels > 0 ? centerPlantPixels / centerPixels : plantCoverage;
  const meanLuminance = lumSum / totalPixels;
  const flatUiRatio = pairCount > 0 ? flatPairs / pairCount : 0;
  const sharpness = gradCount > 0 ? gradSum / gradCount : 0;
  const gridLineCount = uniformHorizLines + uniformVertLines;

  const aspectRatio = Math.max(naturalWidth, naturalHeight) / Math.max(1, Math.min(naturalWidth, naturalHeight));
  const hasScreenshotName = source !== 'camera' && SCREENSHOT_NAME_RE.test(fileName);
  const hasCollageName = source !== 'camera' && COLLAGE_NAME_RE.test(fileName);

  const likelyCollage =
    hasCollageName ||
    (gridLineCount >= 2 && (uniformHorizLines >= 1 || uniformVertLines >= 1) && plantCoverage < 0.72);

  const likelyScreenshot =
    (hasScreenshotName && (flatUiRatio > 0.28 || greenCoverage < 0.55 || aspectRatio > 1.85)) ||
    (flatUiRatio > 0.56 && greenCoverage < 0.18 && gridLineCount >= 1) ||
    (flatUiRatio > 0.72 && plantCoverage < 0.06);

  const likelyNotPlant = plantCoverage < 0.055 && centerPlantCoverage < 0.07;
  const likelySmallLeaf =
    !likelyNotPlant &&
    plantCoverage >= 0.055 &&
    plantCoverage < 0.16 &&
    centerPlantCoverage < 0.22;

  const poorLighting = meanLuminance < 22 || meanLuminance > 246;
  const tooBlurry = sharpness < 14;

  // Quality score reflects framing & clarity only — completely independent from disease confidence
  const coveragePoints = Math.min(40, Math.round((Math.max(plantCoverage, centerPlantCoverage) / 0.55) * 40));
  const sharpnessPoints = Math.min(30, Math.round((sharpness / 85) * 30));
  const lightingDist = Math.abs(meanLuminance - 128) / 128;
  const lightingPoints = Math.max(0, Math.round((1 - lightingDist) * 20));
  const uiPenalty = likelyScreenshot || likelyCollage ? 10 : Math.round(Math.min(10, flatUiRatio * 12));
  const clarityBonus = 10 - uiPenalty;
  let score = Math.max(5, Math.min(99, coveragePoints + sharpnessPoints + lightingPoints + clarityBonus));

  let issueType = 'ok';
  const reasons = [];

  if (likelyCollage) {
    issueType = 'collage';
    reasons.push(s.collageReason);
    score = Math.min(score, 32);
  } else if (likelyScreenshot) {
    issueType = 'screenshot';
    reasons.push(s.screenshotReason);
    score = Math.min(score, 28);
  } else if (likelyNotPlant) {
    issueType = 'not_plant';
    reasons.push(s.notPlantReason);
    score = Math.min(score, 26);
  } else if (likelySmallLeaf) {
    issueType = 'small_leaf';
    reasons.push(s.smallLeafReason);
    score = Math.min(score, 44);
  } else if (poorLighting) {
    issueType = 'lighting';
    reasons.push(s.lightingReason);
    score = Math.min(score, 38);
  } else if (tooBlurry) {
    issueType = 'blurry';
    reasons.push(s.blurryReason);
    score = Math.min(score, 36);
  }

  const passed = issueType === 'ok';
  if (passed) {
    reasons.push(s.goodReason);
  }

  return {
    passed,
    score,
    label: passed ? s.goodLabel : s.needsImprovementLabel,
    likelyPlantOrLeaf: !likelyNotPlant && !likelyScreenshot,
    issueType,
    reasons,
    metrics: {
      plantCoverage: Number(plantCoverage.toFixed(3)),
      centerPlantCoverage: Number(centerPlantCoverage.toFixed(3)),
      sharpness: Number(sharpness.toFixed(1)),
      meanLuminance: Number(meanLuminance.toFixed(1)),
      flatUiRatio: Number(flatUiRatio.toFixed(3)),
      gridLineCount,
    },
  };
}

/**
 * Loads the selected image in the browser, samples pixels via canvas, and checks quality.
 */
export async function assessPlantImageQuality(selectedImage, language = 'en') {
  const s = getQualityStrings(language);

  if (!selectedImage?.previewUrl || typeof document === 'undefined' || typeof Image === 'undefined') {
    return {
      passed: true,
      score: 80,
      label: s.goodLabel,
      likelyPlantOrLeaf: true,
      issueType: 'ok',
      reasons: [s.goodReason],
    };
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
          resolve({
            passed: true,
            score: 80,
            label: s.goodLabel,
            likelyPlantOrLeaf: true,
            issueType: 'ok',
            reasons: [s.goodReason],
          });
          return;
        }

        ctx.drawImage(img, 0, 0, width, height);
        const imageData = ctx.getImageData(0, 0, width, height);
        resolve(
          evaluateImageQualityFromPixels({
            pixels: imageData.data,
            width,
            height,
            naturalWidth,
            naturalHeight,
            fileName: selectedImage.fileName || '',
            source: selectedImage.source || 'upload',
            language,
          })
        );
      } catch {
        resolve({
          passed: true,
          score: 80,
          label: s.goodLabel,
          likelyPlantOrLeaf: true,
          issueType: 'ok',
          reasons: [s.goodReason],
        });
      }
    };
    img.onerror = () => {
      resolve({
        passed: false,
        score: 10,
        label: s.needsImprovementLabel,
        likelyPlantOrLeaf: false,
        issueType: 'blurry',
        reasons: [s.blurryReason],
      });
    };
    img.src = selectedImage.previewUrl;
  });
}

/**
 * Builds a "Photo needs improvement" result object without any disease diagnosis or treatment.
 */
export function buildQualityFailureResult({ quality, fileName, language = 'en' }) {
  const isKn = language === 'kn';
  return {
    isDemo: false,
    isVerifiedDatabase: false,
    provider: 'precheck',
    model: 'image-quality-gate',
    analyzedFileName: fileName || 'plant-photo.jpg',
    isClearImage: false,
    imageQuality: quality,
    imageQualityNote: quality?.reasons?.[0] || '',
    plantName: '',
    possibleDisease: null,
    diseaseConfidence: null,
    confidence: null,
    confidenceLabel: isKn ? 'ರೋಗ ಅಂದಾಜು ತಡೆಹಿಡಿಯಲಾಗಿದೆ' : 'Diagnosis withheld — improve photo first',
    statusTone: 'caution',
    severity: isKn ? 'ಫೋಟೋವನ್ನು ಸುಧಾರಿಸಬೇಕಾಗಿದೆ' : 'Photo needs improvement',
    summary:
      quality?.reasons?.[0] ||
      (isKn
        ? 'ಸಸ್ಯದ ಎಲೆಯನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ಪರೀಕ್ಷಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ನೈಜ ಎಲೆಯ ಹತ್ತಿರದ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'This photo could not be reliably checked for plant leaf details. Please upload a clearer close-up of the actual plant.'),
    uncertaintyNote: isKn
      ? 'ಚಿತ್ರದ ಗುಣಮಟ್ಟದ ಅಂಕವು ಫೋಟೋ ಸ್ಪಷ್ಟತೆಯನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತದೆ, ರೋಗದ ಖಚಿತತೆಯನ್ನಲ್ಲ.'
      : 'The image quality score only reflects photo framing and clarity—it is not a disease confidence score.',
    dependsOnContext: false,
    contextPromptReason: '',
    symptoms: [],
    alternativePossibilities: [],
    treatment: null,
    expertReminder: isKn
      ? 'ಸ್ಪಷ್ಟವಾದ ನೈಜ ಸಸ್ಯದ ಫೋಟೋವನ್ನು ಕ್ರಾಪ್ ಮಾಡಿ ಅಥವಾ ಮರು-ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ನಂತರವೇ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯವನ್ನು ತೋರಿಸಲಾಗುತ್ತದೆ.'
      : 'PlantCare AI withholds disease guesses and care suggestions until a clear close-up plant photo is provided.',
  };
}
