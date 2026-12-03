/**
 * Soil Scanner & Fertility Check logic.
 * - Strictly separates "user-entered", "sensor-measured", and "visual estimate" results.
 * - Never fabricates pH, moisture, temperature, or NPK numbers.
 * - Never prescribes unsupported fertilizer amounts or promises yield increases.
 */

import { CROP_GUIDE_DATA } from '../data/cropGuideData.js';
import { getLocalizedCropName, searchCropGuides } from './cropGuideBuilder.js';

export const SOIL_TYPES = [
  'unknown',
  'loamy',
  'sandy',
  'clay',
  'silt',
  'red_laterite',
  'black_cotton',
  'potting_mix',
];

export const MEASUREMENT_SOURCES = ['user-entered', 'sensor-measured'];

function parseOptionalNumber(rawValue) {
  if (rawValue === '' || rawValue === null || rawValue === undefined) {
    return null;
  }
  const num = Number(String(rawValue).trim());
  return Number.isFinite(num) ? num : NaN;
}

/**
 * Validates all user-supplied soil inputs with realistic agricultural bounds.
 * @returns {{ valid: boolean, errors: Record<string, string>, parsed: object }}
 */
export function validateSoilInputs(inputs = {}, language = 'en') {
  const isKn = language === 'kn';
  const errors = {};

  const ph = parseOptionalNumber(inputs.ph);
  const moisture = parseOptionalNumber(inputs.moisture);
  const temperature = parseOptionalNumber(inputs.temperature);
  const nitrogen = parseOptionalNumber(inputs.nitrogen);
  const phosphorus = parseOptionalNumber(inputs.phosphorus);
  const potassium = parseOptionalNumber(inputs.potassium);

  if (Number.isNaN(ph) || (ph !== null && (ph < 3.0 || ph > 10.0))) {
    errors.ph = isKn
      ? 'ಮಣ್ಣಿನ pH ಮೌಲ್ಯ 3.0 ರಿಂದ 10.0 ನಡುವೆ ಇರಬೇಕು.'
      : 'Soil pH must be a valid number between 3.0 and 10.0.';
  }

  if (Number.isNaN(moisture) || (moisture !== null && (moisture < 0 || moisture > 100))) {
    errors.moisture = isKn
      ? 'ಮಣ್ಣಿನ ತೇವಾಂಶ 0% ರಿಂದ 100% ನಡುವೆ ಇರಬೇಕು.'
      : 'Soil moisture must be between 0% and 100%.';
  }

  if (Number.isNaN(temperature) || (temperature !== null && (temperature < -10 || temperature > 60))) {
    errors.temperature = isKn
      ? 'ಮಣ್ಣಿನ ತಾಪಮಾನ -10°C ರಿಂದ 60°C ನಡುವೆ ಇರಬೇಕು.'
      : 'Soil temperature must be between -10°C and 60°C.';
  }

  const checkNutrient = (val, key, maxVal, labelEn, labelKn) => {
    if (Number.isNaN(val) || (val !== null && (val < 0 || val > maxVal))) {
      errors[key] = isKn
        ? `${labelKn} ಮೌಲ್ಯ 0 ರಿಂದ ${maxVal} ಒಳಗೆ ಇರಬೇಕು.`
        : `${labelEn} must be between 0 and ${maxVal}.`;
    }
  };

  checkNutrient(nitrogen, 'nitrogen', 2000, 'Nitrogen (N)', 'ಸಾರಜನಕ (N)');
  checkNutrient(phosphorus, 'phosphorus', 1000, 'Phosphorus (P)', 'ರಂಜಕ (P)');
  checkNutrient(potassium, 'potassium', 2000, 'Potassium (K)', 'ಪೊಟ್ಯಾಸಿಯಮ್ (K)');

  return {
    valid: Object.keys(errors).length === 0,
    errors,
    parsed: {
      ph,
      moisture,
      temperature,
      nitrogen,
      phosphorus,
      potassium,
      npkUnit: inputs.npkUnit === 'ppm' ? 'ppm' : 'kg/ha',
      soilType: SOIL_TYPES.includes(inputs.soilType) ? inputs.soilType : 'unknown',
      crop: String(inputs.crop || '').trim(),
      location: String(inputs.location || '').trim(),
      measurementSource:
        inputs.measurementSource === 'sensor-measured' ? 'sensor-measured' : 'user-entered',
    },
  };
}

/**
 * Pure pixel-level visual surface descriptor for optional soil photos.
 * Explicitly returns ONLY qualitative surface appearance ("visual estimate"),
 * never fabricated pH, moisture %, or NPK values.
 */
export function describeSoilPhotoFromPixels({ pixels, width, height, language = 'en' }) {
  const isKn = language === 'kn';
  if (!pixels || width < 8 || height < 8) {
    return null;
  }

  const total = width * height;
  let rSum = 0;
  let gSum = 0;
  let bSum = 0;
  let darkCount = 0;
  let paleCount = 0;
  let reddishCount = 0;
  let greenCount = 0;
  let brightGlareCount = 0;

  for (let i = 0; i < total; i++) {
    const idx = i * 4;
    const r = pixels[idx];
    const g = pixels[idx + 1];
    const b = pixels[idx + 2];
    const lum = 0.299 * r + 0.587 * g + 0.114 * b;

    rSum += r;
    gSum += g;
    bSum += b;

    if (lum < 78) darkCount++;
    if (lum > 168 && Math.abs(r - b) < 35) paleCount++;
    if (r > g * 1.16 && r > b * 1.28 && lum >= 55 && lum <= 185) reddishCount++;
    if (g > r * 1.06 && g > b * 1.12 && r - b < 30) greenCount++;
    if (lum > 238) brightGlareCount++;
  }

  const meanLum = (0.299 * rSum + 0.587 * gSum + 0.114 * bSum) / total;
  const darkRatio = darkCount / total;
  const paleRatio = paleCount / total;
  const redRatio = reddishCount / total;
  const greenRatio = greenCount / total;
  const glareRatio = brightGlareCount / total;

  const observations = [];
  if (greenRatio > 0.42) {
    observations.push(
      isKn
        ? 'ಚಿತ್ರದಲ್ಲಿ ಹೆಚ್ಚಾಗಿ ಹಸಿರು ಎಲೆಗಳು ಅಥವಾ ಸಸ್ಯಾವರಣ ಕಾಣಿಸುತ್ತಿದೆ; ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಿಸಲು ಬರಿಯ ಮಣ್ಣಿನ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'This photo mostly shows green foliage or weeds rather than bare soil; clear surface litter slightly if inspecting topsoil.'
    );
  } else if (redRatio > 0.35) {
    observations.push(
      isKn
        ? 'ಕೆಂಪು / ಕಬ್ಬಿಣಾಂಶದಂತಹ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಬಣ್ಣ ಕಾಣಿಸುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು).'
        : 'Soil surface shows a warm reddish or iron-rich mineral tone (visual appearance only).'
    );
  } else if (darkRatio > 0.52) {
    observations.push(
      isKn
        ? 'ಗಾಢ ಬಣ್ಣದ ಮೇಲ್ಮೈ ಕಾಣಿಸುತ್ತಿದೆ—ಇದು ತೇವಾಂಶ, ನೆರಳು ಅಥವಾ ಸಾವಯವ ಪದಾರ್ಥದಿಂದ ಇರಬಹುದು (ದೃಶ್ಯ ಅಂದಾಜು).'
        : 'Soil surface appears dark, which can indicate organic matter, surface dampness, or camera shadow.'
    );
  } else if (paleRatio > 0.45 || meanLum > 165) {
    observations.push(
      isKn
        ? 'ತೆಳು / ಒಣಗಿದ ಅಥವಾ ಮರಳು ಮಿಶ್ರಿತ ಮೇಲ್ಮೈಯಂತೆ ಕಾಣುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು).'
        : 'Soil surface appears pale or dry/sandy on top; subsurface moisture below the top inch may differ.'
    );
  } else {
    observations.push(
      isKn
        ? 'ಮಧ್ಯಮ ಕಂದು ಬಣ್ಣದ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ವಿನ್ಯಾಸ ಕಾಣಿಸುತ್ತಿದೆ (ದೃಶ್ಯ ಅಂದಾಜು).'
        : 'Surface shows a medium-brown soil texture (visual appearance only).'
    );
  }

  if (glareRatio > 0.18 && greenRatio <= 0.42) {
    observations.push(
      isKn
        ? 'ಮೇಲ್ಮೈಯಲ್ಲಿ ಹೊಳಪು ಅಥವಾ ನೀರಿನ ಪ್ರತಿಫಲನ ಕಾಣಿಸುತ್ತಿದೆ—ನೀರು ನಿಂತಿದೆಯೇ ಎಂದು ಕೈಯಿಂದ ಪರಿಶೀಲಿಸಿ.'
        : 'Noticeable surface sheen/highlights—check in person for standing water or crusting.'
    );
  }

  return {
    sourceTag: 'visual estimate',
    observations,
    limitationNote: isKn
      ? 'ಫೋಟೋದಿಂದ ಮಣ್ಣಿನ ಮೇಲ್ಮೈ ಬಣ್ಣ ಮತ್ತು ರಚನೆಯನ್ನು ಮಾತ್ರ ಅಂದಾಜಿಸಬಹುದು; ಇದರಿಂದ pH, ತೇವಾಂಶದ ಶೇಕಡಾವಾರು ಅಥವಾ N-P-K ಪೋಷಕಾಂಶಗಳನ್ನು ನಿಖರವಾಗಿ ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ.'
      : 'A photo may help describe visible surface features, but it cannot reliably measure soil pH, moisture %, or NPK nutrient levels.',
  };
}

export async function analyzeSoilPhotoInBrowser(imageUrl, language = 'en') {
  if (!imageUrl || typeof document === 'undefined' || typeof Image === 'undefined') {
    return null;
  }

  return new Promise((resolve) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => {
      try {
        const scale = Math.min(1, 96 / Math.max(img.naturalWidth || 1, img.naturalHeight || 1));
        const width = Math.max(8, Math.round((img.naturalWidth || 96) * scale));
        const height = Math.max(8, Math.round((img.naturalHeight || 96) * scale));
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(null);
          return;
        }
        ctx.drawImage(img, 0, 0, width, height);
        const data = ctx.getImageData(0, 0, width, height).data;
        resolve(describeSoilPhotoFromPixels({ pixels: data, width, height, language }));
      } catch {
        resolve(null);
      }
    };
    img.onerror = () => resolve(null);
    img.src = imageUrl;
  });
}

function classifyNpkValue(value, nutrient, unit) {
  // General reference thresholds (kg/ha approx ICAR Soil Health Card ranges; ppm approx equivalent 0-15cm slice /2.24)
  const factor = unit === 'ppm' ? 1 / 2.24 : 1;
  const bounds = {
    nitrogen: { low: 280 * factor, high: 560 * factor },
    phosphorus: { low: 11 * factor, high: 25 * factor },
    potassium: { low: 110 * factor, high: 280 * factor },
  }[nutrient];

  if (value < bounds.low) return 'low';
  if (value > bounds.high) return 'high';
  return 'optimal';
}

/**
 * Evaluates soil fertility check honestly using ONLY supplied measurements + optional photo visual estimate.
 */
export function evaluateSoilFertility({
  inputs = {},
  photoEstimate = null,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const validation = validateSoilInputs(inputs, language);
  if (!validation.valid) {
    return { valid: false, errors: validation.errors, report: null };
  }

  const p = validation.parsed;
  const sourceTag = p.measurementSource; // 'user-entered' | 'sensor-measured'
  const healthySoilStats = CROP_GUIDE_DATA.soilSummary.Healthy;

  const parameters = [];
  const missingFields = [];
  const concerns = [];
  const generalGuidance = [];

  // 1. Soil pH
  if (p.ph !== null) {
    let status = 'optimal';
    let detail = '';
    if (p.ph < 5.5) {
      status = 'low';
      detail = isKn
        ? `ಆಮ್ಲೀಯ ಮಣ್ಣು (pH ${p.ph}): ಕ್ಯಾಲ್ಸಿಯಂ/ರಂಜಕ ಲಭ್ಯತೆ ಕಡಿಮೆಯಾಗಬಹುದು.`
        : `Strongly acidic (pH ${p.ph}): Nutrient availability (especially phosphorus and calcium) can drop below pH 5.5.`;
      concerns.push(detail);
    } else if (p.ph < 6.0) {
      status = 'caution';
      detail = isKn
        ? `ಸ್ವಲ್ಪ ಆಮ್ಲೀಯ ಮಣ್ಣು (pH ${p.ph}): ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ 6.0–7.5 ವ್ಯಾಪ್ತಿ ಸೂಕ್ತವಾಗಿರುತ್ತದೆ.`
        : `Slightly acidic (pH ${p.ph}): Many common crops prefer pH 6.0–7.5 (except acid-loving crops).`;
    } else if (p.ph <= 7.5) {
      status = 'optimal';
      detail = isKn
        ? `ಸಮತೋಲಿತ pH (${p.ph}): ಹೆಚ್ಚಿನ ತೋಟದ ಮತ್ತು ಕೃಷಿ ಬೆಳೆಗಳಿಗೆ ಅನುಕೂಲಕರ ವ್ಯಾಪ್ತಿ (6.0–7.5).`
        : `Neutral / optimal range (pH ${p.ph}): Supports good nutrient availability for most crops.`;
    } else if (p.ph <= 8.2) {
      status = 'caution';
      detail = isKn
        ? `ಸ್ವಲ್ಪ ಕ್ಷಾರೀಯ ಮಣ್ಣು (pH ${p.ph}): ಕಬ್ಬಿಣ ಮತ್ತು ಸತುವಿನಂತಹ ಸೂಕ್ಷ್ಮ ಪೋಷಕಾಂಶಗಳ ಕೊರತೆ ಕಾಣಿಸಬಹುದು.`
        : `Slightly alkaline (pH ${p.ph}): Micronutrients like iron and zinc may become less available above pH 7.5.`;
      concerns.push(detail);
    } else {
      status = 'high';
      detail = isKn
        ? `ಹೆಚ್ಚು ಕ್ಷಾರೀಯ ಮಣ್ಣು (pH ${p.ph}): ಬೆಳೆಯ ಬೇರುಗಳಿಗೆ ಒತ್ತಡ ಮತ್ತು ಪೋಷಕಾಂಶ ಹೀರುವಿಕೆಯಲ್ಲಿ ತೊಂದರೆ ಉಂಟಾಗಬಹುದು.`
        : `Strongly alkaline (pH ${p.ph}): High pH can restrict micronutrient uptake and stress seedlings.`;
      concerns.push(detail);
    }

    parameters.push({
      id: 'ph',
      label: isKn ? 'ಮಣ್ಣಿನ pH' : 'Soil pH',
      valueText: `${p.ph} pH`,
      status,
      sourceTag,
      explanation: detail,
    });
  } else {
    missingFields.push(isKn ? 'ಮಣ್ಣಿನ pH' : 'Soil pH');
  }

  // 2. Soil Moisture (%)
  if (p.moisture !== null) {
    let status = 'optimal';
    let detail = '';
    if (p.moisture < 18) {
      status = 'low';
      detail = isKn
        ? `ಕಡಿಮೆ ತೇವಾಂಶ (${p.moisture}%): ಸಸ್ಯಗಳು ಒಣ ಒತ್ತಡಕ್ಕೆ ಒಳಗಾಗಬಹುದು (ಡೇಟಾಸೆಟ್ ಆರೋಗ್ಯಕರ ಸರಾಸರಿ ${healthySoilStats.moisture.avg}%).`
        : `Dry range (${p.moisture}%): Plants can experience water stress below ~18–20% (dataset Healthy avg: ${healthySoilStats.moisture.avg}%).`;
      concerns.push(detail);
    } else if (p.moisture <= 45) {
      status = 'optimal';
      detail = isKn
        ? `ಸೂಕ್ತ ತೇವಾಂಶ ವ್ಯಾಪ್ತಿ (${p.moisture}%): ಬೇರುಗಳ ಆರೋಗ್ಯಕರ ಬೆಳವಣಿಗೆಗೆ ಸಹಾಯಕ.`
        : `Moderate moisture (${p.moisture}%): Generally supportive of root uptake if drainage is clear.`;
    } else {
      status = 'high';
      detail = isKn
        ? `ಅತಿಯಾದ ತೇವಾಂಶ (${p.moisture}%): ನೀರು ನಿಂತು ಬೇರು ಕೊಳೆಯುವ ಅಪಾಯ ಇರಬಹುದು.`
        : `Very wet (${p.moisture}%): Excessive moisture can reduce root oxygen and encourage root rot.`;
      concerns.push(detail);
    }

    parameters.push({
      id: 'moisture',
      label: isKn ? 'ಮಣ್ಣಿನ ತೇವಾಂಶ' : 'Soil Moisture',
      valueText: `${p.moisture}%`,
      status,
      sourceTag,
      explanation: detail,
    });
  } else {
    missingFields.push(isKn ? 'ಮಣ್ಣಿನ ತೇವಾಂಶ (%)' : 'Soil moisture (%)');
  }

  // 3. Soil Temperature (°C)
  if (p.temperature !== null) {
    let status = 'optimal';
    let detail = '';
    if (p.temperature < 12) {
      status = 'low';
      detail = isKn
        ? `ತಂಪಾದ ಮಣ್ಣು (${p.temperature}°C): ಬೀಜ ಮೊಳಕೆಯೊಡೆಯುವುದು ಮತ್ತು ಬೇರಿನ ಚಟುವಟಿಕೆ ನಿಧಾನವಾಗಬಹುದು.`
        : `Cool soil (${p.temperature}°C): Germination and root nutrient uptake can slow below 12°C.`;
      concerns.push(detail);
    } else if (p.temperature <= 32) {
      status = 'optimal';
      detail = isKn
        ? `ಅನುಕೂಲಕರ ಮಣ್ಣಿನ ತಾಪಮಾನ (${p.temperature}°C).`
        : `Moderate soil temperature (${p.temperature}°C): Comfortable for active root growth.`;
    } else {
      status = 'high';
      detail = isKn
        ? `ಬಿಸಿಯಾದ ಮಣ್ಣು (${p.temperature}°C): ತೇವಾಂಶ ಬೇಗ ಆವಿಯಾಗಬಹುದು; ಸಾವಯವ ಮಲ್ಚ್ ಸಹಾಯ ಮಾಡುತ್ತದೆ.`
        : `Warm soil (${p.temperature}°C): Rapid evaporation and root heat stress are possible; mulching helps buffer heat.`;
      concerns.push(detail);
    }

    parameters.push({
      id: 'temperature',
      label: isKn ? 'ಮಣ್ಣಿನ ತಾಪಮಾನ' : 'Soil Temperature',
      valueText: `${p.temperature} °C`,
      status,
      sourceTag,
      explanation: detail,
    });
  } else {
    missingFields.push(isKn ? 'ಮಣ್ಣಿನ ತಾಪಮಾನ (°C)' : 'Soil temperature (°C)');
  }

  // 4. Soil Type
  if (p.soilType !== 'unknown') {
    const soilTypeInfo = {
      loamy: {
        en: 'Loamy soil balances drainage and nutrient holding well.',
        kn: 'ಗೋಡು ಮಣ್ಣು (Loamy): ನೀರು ಬಸಿದುಹೋಗುವಿಕೆ ಮತ್ತು ಪೋಷಕಾಂಶ ಹಿಡಿದಿಟ್ಟುಕೊಳ್ಳುವಿಕೆ ಸಮತೋಲಿತವಾಗಿರುತ್ತದೆ.',
      },
      sandy: {
        en: 'Sandy soil drains fast and can leach nutrients quickly; organic compost helps retain moisture.',
        kn: 'ಮರಳು ಮಿಶ್ರಿತ ಮಣ್ಣು: ನೀರು ಮತ್ತು ಪೋಷಕಾಂಶಗಳು ಬೇಗ ಬಸಿದುಹೋಗುತ್ತವೆ; ಕಾಂಪೋಸ್ಟ್ ಸೇರಿಸುವುದು ಉಪಯುಕ್ತ.',
      },
      clay: {
        en: 'Clay soil holds nutrients well but compacts easily and can stay waterlogged.',
        kn: 'ಜೇಡಿ ಮಣ್ಣು: ಪೋಷಕಾಂಶಗಳನ್ನು ಹಿಡಿದಿಡುತ್ತದೆ, ಆದರೆ ಗಟ್ಟಿಯಾಗುವ ಮತ್ತು ನೀರು ನಿಲ್ಲುವ ಅಪಾಯ ಹೆಚ್ಚು.',
      },
      silt: {
        en: 'Silty soil stays fertile and moist, though surface crusting can limit aeration.',
        kn: 'ಮೆಕ್ಕಲು ಮಣ್ಣು: ಫಲವತ್ತತೆ ಚೆನ್ನಾಗಿರುತ್ತದೆ, ಆದರೆ ಮೇಲ್ಮೈ ಗಟ್ಟಿಯಾಗದಂತೆ ನೋಡಿಕೊಳ್ಳಬೇಕು.',
      },
      red_laterite: {
        en: 'Red/lateritic soil often drains quickly and may trend mildly acidic and low in organic matter.',
        kn: 'ಕೆಂಪು / ಲ್ಯಾಟರೈಟ್ ಮಣ್ಣು: ನೀರು ಬೇಗ ಬಸಿದುಹೋಗುತ್ತದೆ ಮತ್ತು ಸಾವಯವ ಪದಾರ್ಥ ಹಾಗೂ pH ಪರಿಶೀಲಿಸುವುದು ಒಳ್ಳೆಯದು.',
      },
      black_cotton: {
        en: 'Black soil holds moisture tightly and cracks when dry; avoid overwatering and check drainage.',
        kn: 'ಕಪ್ಪು ಮಣ್ಣು: ತೇವಾಂಶವನ್ನು ಹೆಚ್ಚು ಕಾಲ ಹಿಡಿದಿಡುತ್ತದೆ ಮತ್ತು ಒಣಗಿದಾಗ ಬಿರುಕು ಬಿಡುತ್ತದೆ; ಬಸಿಗಾಲುವೆ ಮುಖ್ಯ.',
      },
      potting_mix: {
        en: 'Container potting mix relies on drainage holes and periodic replenishment of organic matter.',
        kn: 'ಕುಂಡದ ಮಣ್ಣು ಮಿಶ್ರಣ: ಕುಂಡದ ರಂಧ್ರಗಳಲ್ಲಿ ನೀರು ಸರಾಗವಾಗಿ ಹೊರಹೋಗುವುದು ಅಗತ್ಯ.',
      },
    }[p.soilType];

    parameters.push({
      id: 'soil_type',
      label: isKn ? 'ಮಣ್ಣಿನ ವಿಧ' : 'Soil Type',
      valueText: p.soilType.replace('_', ' '),
      status: 'info',
      sourceTag: 'user-entered',
      explanation: isKn ? soilTypeInfo.kn : soilTypeInfo.en,
    });
  } else {
    missingFields.push(isKn ? 'ಮಣ್ಣಿನ ವಿಧ' : 'Soil type');
  }

  // 5. NPK Nutrients
  const npkList = [
    { key: 'nitrogen', en: 'Nitrogen (N)', kn: 'ಸಾರಜನಕ (N)' },
    { key: 'phosphorus', en: 'Phosphorus (P)', kn: 'ರಂಜಕ (P)' },
    { key: 'potassium', en: 'Potassium (K)', kn: 'ಪೊಟ್ಯಾಸಿಯಮ್ (K)' },
  ];

  for (const item of npkList) {
    const val = p[item.key];
    if (val !== null) {
      const level = classifyNpkValue(val, item.key, p.npkUnit);
      let explanation = '';
      if (level === 'low') {
        explanation = isKn
          ? `${item.kn} (${val} ${p.npkUnit}) ಕಡಿಮೆ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ — ಮಣ್ಣು ಪರೀಕ್ಷಾ ವರದಿಯಂತೆ ಸಾವಯವ ಗೊಬ್ಬರ ಅಥವಾ ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ಬೇಕಾಗಬಹುದು.`
          : `${item.en} (${val} ${p.npkUnit}) appears in a lower reference range; discuss organic compost or crop-appropriate supplementation with a local advisor.`;
        concerns.push(explanation);
      } else if (level === 'high') {
        explanation = isKn
          ? `${item.kn} (${val} ${p.npkUnit}) ಹೆಚ್ಚಿನ ಮಟ್ಟದಲ್ಲಿದೆ — ಅನಗತ್ಯ ಹೆಚ್ಚುವರಿ ಗೊಬ್ಬರ ಹಾಕುವುದನ್ನು ತಪ್ಪಿಸಿ.`
          : `${item.en} (${val} ${p.npkUnit}) appears elevated; avoid unnecessary extra supplementation to prevent leaf burn or nutrient imbalance.`;
        concerns.push(explanation);
      } else {
        explanation = isKn
          ? `${item.kn} (${val} ${p.npkUnit}) ಮಧ್ಯಮ/ಸೂಕ್ತ ವ್ಯಾಪ್ತಿಯಲ್ಲಿದೆ.`
          : `${item.en} (${val} ${p.npkUnit}) is within a moderate general range.`;
      }

      parameters.push({
        id: item.key,
        label: isKn ? item.kn : item.en,
        valueText: `${val} ${p.npkUnit}`,
        status: level === 'optimal' ? 'optimal' : 'caution',
        sourceTag,
        explanation,
      });
    } else {
      missingFields.push(isKn ? `${item.kn} (${p.npkUnit})` : `${item.en} (${p.npkUnit})`);
    }
  }

  const numericMeasurementCount = [
    p.ph,
    p.moisture,
    p.temperature,
    p.nitrogen,
    p.phosphorus,
    p.potassium,
  ].filter((v) => v !== null).length;

  const hasAnyLabOrSensor = numericMeasurementCount > 0;
  const hasSoilTypeOnly = !hasAnyLabOrSensor && p.soilType !== 'unknown';

  // Crop-specific grounded guidance when crop is named
  let cropGuidance = null;
  if (p.crop) {
    const matches = searchCropGuides(p.crop, language);
    const matchedCrop = matches[0] || null;
    if (matchedCrop) {
      const hasRootIssues = matchedCrop.problems.some((prob) =>
        /root|wilt|panama|rot|tuber/i.test(`${prob.diseaseName} ${prob.affectedPlantPart}`)
      );
      const hasExcessNitrogenWarning = matchedCrop.problems.some((prob) =>
        /nitrogen/i.test(`${prob.preventionMethod} ${prob.biologicalControl}`)
      );

      const notes = [];
      if (hasRootIssues) {
        notes.push(
          isKn
            ? `${getLocalizedCropName(matchedCrop.name, 'kn')} ಬೆಳೆಯ ಉಲ್ಲೇಖ ದಾಖಲೆಗಳಲ್ಲಿ ಬೇರು/ಬಾಡುವಿಕೆ (root/wilt) ಸಮಸ್ಯೆ ಇರುವುದರಿಂದ ನೀರು ನಿಲ್ಲದ ಬಸಿಗಾಲುವೆ ಪರೀಕ್ಷಿಸುವುದು ಬಹಳ ಮುಖ್ಯ.`
            : `Verified Kaggle records for ${matchedCrop.name} include root/wilt diseases, so good drainage and avoiding waterlogged soil are especially important.`
        );
      }
      if (hasExcessNitrogenWarning) {
        notes.push(
          isKn
            ? `${getLocalizedCropName(matchedCrop.name, 'kn')} ಬೆಳೆಯಲ್ಲಿ ಅತಿಯಾದ ಸಾರಜನಕ (Nitrogen) ಎಲೆ ರೋಗಗಳ ಅಪಾಯ ಹೆಚ್ಚಿಸಬಹುದು ಎಂದು ಉಲ್ಲೇಖಗಳು ತಿಳಿಸುತ್ತವೆ.`
            : `Reference prevention notes for ${matchedCrop.name} advise balanced nitrogen and avoiding excess nitrogen fertilizer.`
        );
      }
      if (notes.length === 0) {
        notes.push(
          isKn
            ? `${getLocalizedCropName(matchedCrop.name, 'kn')} ಬೆಳೆಗೆ ಬಿತ್ತನೆಗೆ ಮುನ್ನ ಮಣ್ಣಿನ pH, ಬಸಿಗಾಲುವೆ ಮತ್ತು ಸಾವಯವ ಪದಾರ್ಥವನ್ನು ಪರಿಶೀಲಿಸಿ.`
            : `Before planting ${matchedCrop.name}, check soil drainage, pH balance, and organic matter using a soil test rather than guessing amendments.`
        );
      }
      cropGuidance = {
        cropName: getLocalizedCropName(matchedCrop.name, language),
        matchedInDataset: true,
        notes,
        source: CROP_GUIDE_DATA.sources.cropLibrary,
      };
    } else {
      cropGuidance = {
        cropName: p.crop,
        matchedInDataset: false,
        notes: [
          isKn
            ? `“${p.crop}” ಬೆಳೆಗೆ ನಿರ್ದಿಷ್ಟ ಡೇಟಾಸೆಟ್ ಮಣ್ಣು ಗುರಿಗಳು ಲಭ್ಯವಿಲ್ಲ. ನಿಖರ pH ಮತ್ತು ಪೋಷಕಾಂಶ ಗುರಿಗಳಿಗಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.`
            : `Verified crop-specific soil targets for “${p.crop}” are not in our dataset. Check recommended pH and nutrient ranges with your local agricultural advisor.`,
        ],
        source: '',
      };
    }
  }

  if (p.location) {
    generalGuidance.push(
      isKn
        ? `${p.location} ಪ್ರದೇಶದ ಮಣ್ಣಿನ ಮಾದರಿ, ಮಳೆ ಮತ್ತು ಬೆಳೆ ಪದ್ಧತಿಗೆ ಅನುಗುಣವಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ಇಲಾಖೆ ಅಥವಾ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದ ಮಾರ್ಗದರ್ಶನ ಪಡೆಯಿರಿ.`
        : `Soil fertility and optimal amendment rates vary around ${p.location}; verify regional recommendations with your nearest agricultural extension office.`
    );
  }

  generalGuidance.push(
    isKn
      ? 'ಚೆನ್ನಾಗಿ ಕೊಳೆತ ಕಾಂಪೋಸ್ಟ್ ಅಥವಾ ಸಾವಯವ ಗೊಬ್ಬರ ಸೇರಿಸುವುದು ಮಣ್ಣಿನ ರಚನೆ ಮತ್ತು ನೀರು ಹಿಡಿದಿಡುವ ಸಾಮರ್ಥ್ಯಕ್ಕೆ ಸಾಮಾನ್ಯವಾಗಿ ಸಹಾಯಕ.'
      : 'Adding well-decomposed compost or organic matter generally supports soil structure and water retention across soil types.'
  );

  const summary = !hasAnyLabOrSensor
    ? isKn
      ? 'ಯಾವುದೇ ಪ್ರಯೋಗಾಲಯ ಅಥವಾ ಸೆನ್ಸರ್ ಮಣ್ಣಿನ ಅಳತೆಗಳನ್ನು ನಮೂದಿಸಿಲ್ಲ. ನಿಖರ ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಫಲಿತಾಂಶಗಳಿಗಾಗಿ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಪ್ರಯೋಗಾಲಯ ಅಥವಾ ಕಿಟ್ ಅಗತ್ಯವಿದೆ.'
      : 'No laboratory measurements or sensor readings were provided yet. A soil laboratory test or calibrated soil test kit is needed to evaluate fertility—photos alone cannot measure pH, moisture, or NPK.'
    : isKn
      ? `${numericMeasurementCount} ಅಳತೆ ಮಾಡಿದ ಮಣ್ಣಿನ ಮೌಲ್ಯಗಳನ್ನು (${sourceTag === 'sensor-measured' ? 'ಸೆನ್ಸರ್-ಅಳತೆ' : 'ಬಳಕೆದಾರರು-ನಮೂದಿಸಿದ'}) ಪರಿಶೀಲಿಸಲಾಗಿದೆ.`
      : `Evaluated ${numericMeasurementCount} soil measurement(s) (${sourceTag}) alongside ${
          photoEstimate ? 'your uploaded soil photo visual estimate' : 'general agronomic reference ranges'
        }.`;

  const fertilizerDisclaimer = isKn
    ? 'ಗಮನಿಸಿ: ರಸಗೊಬ್ಬರದ ಪ್ರಮಾಣವು ನಿಖರ ಮಣ್ಣು ಪರೀಕ್ಷೆಯ ಮೌಲ್ಯಗಳು, ಬೆಳೆ ವಿಧ ಮತ್ತು ಸ್ಥಳೀಯ ಪರಿಸ್ಥಿತಿಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತದೆ. ಇಲ್ಲಿ ಯಾವುದೇ ಅಂದಾಜು ಗೊಬ್ಬರ ಪ್ರಮಾಣ ಅಥವಾ ಇಳುವರಿ ಖಾತರಿಯನ್ನು ನೀಡುವುದಿಲ್ಲ—ಪ್ರಮುಖ ನಿರ್ಧಾರಗಳಿಗೆ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.'
    : 'Important: Fertilizer recommendations depend on accurate lab/kit measurements, crop needs, and local conditions. PlantCare AI does not prescribe unsupported fertilizer quantities or promise higher yields—confirm important decisions with a soil test or local agricultural advisor.';

  return {
    valid: true,
    errors: {},
    report: {
      hasAnyLabOrSensor,
      hasSoilTypeOnly,
      needsLabTestNotice: !hasAnyLabOrSensor,
      crop: p.crop,
      location: p.location,
      measurementSource: sourceTag,
      summary,
      parameters,
      photoEstimate,
      missingFields,
      concerns,
      generalGuidance,
      cropGuidance,
      fertilizerDisclaimer,
    },
  };
}
