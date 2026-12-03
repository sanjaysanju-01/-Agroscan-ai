import { CROP_GUIDE_DATA } from '../data/cropGuideData.js';
import { buildCropGuideDetails, searchCropGuides } from './cropGuideBuilder.js';

const CROP_SEARCH_ALIASES = {
  pepper: 'chili',
  'pepper bell': 'chili',
  bell: 'chili',
  corn: 'maize',
  grape: 'grapes',
  squash: 'cucumber',
};

function cleanCropCandidate(rawName = '') {
  return String(rawName || '')
    .replace(/\(.*?\)/g, ' ')
    .replace(/-like\b/gi, ' ')
    .replace(/\bfoliage\b|\bleaf\b|\bplant\b/gi, ' ')
    .replace(/[^\p{L}\p{N}\s]+/gu, ' ')
    .trim();
}

function findVerifiedCropGuide(plantType = '', detectedPlantName = '', language = 'en') {
  const candidates = [cleanCropCandidate(plantType), cleanCropCandidate(detectedPlantName)].filter(
    (c) => c.length >= 3
  );

  for (const candidate of candidates) {
    const directMatches = searchCropGuides(candidate, language);
    if (directMatches.length > 0) {
      return directMatches[0];
    }

    const words = candidate.toLowerCase().split(/\s+/);
    for (const word of words) {
      const alias = CROP_SEARCH_ALIASES[word] || word;
      if (alias.length >= 3) {
        const aliasMatches = searchCropGuides(alias, language);
        if (aliasMatches.length > 0) {
          return aliasMatches[0];
        }
      }
    }
  }

  return null;
}

/**
 * Builds contextual general guidance notes when a user shares their plant type
 * and location, without inventing dosages or region-specific legal claims.
 *
 * @param {{
 *   plantType?: string,
 *   growingSetting?: 'edible' | 'ornamental' | 'indoor' | '',
 *   location?: string,
 *   hasProductOptions?: boolean,
 *   language?: 'en' | 'kn',
 * }} params
 * @returns {{ notes: string[], extensionSuggestion: string }}
 */
export function buildContextualGuidance({
  plantType = '',
  growingSetting = '',
  location = '',
  hasProductOptions = true,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const notes = [];
  const trimmedPlant = plantType.trim();
  const trimmedLocation = location.trim();

  if (trimmedPlant) {
    notes.push(
      isKn
        ? `${trimmedPlant} ಸಸ್ಯಕ್ಕೆ ಯಾವುದೇ ಕತ್ತರಿಸುವಿಕೆ, ನೀರಿನ ಬದಲಾವಣೆ ಅಥವಾ ಉತ್ಪನ್ನ ಬಳಸುವ ಮೊದಲು ಅದು ಆ ತಳಿಗೆ ಸುರಕ್ಷಿತವೇ ಎಂಬುದನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.`
        : `For ${trimmedPlant}, verify that any pruning, soil moisture change, or garden product you consider is safe for that exact species or cultivar.`
    );
  }

  if (growingSetting === 'edible') {
    notes.push(
      isKn
        ? hasProductOptions
          ? 'ಇದು ಆಹಾರ ಬೆಳೆಯಾಗಿರುವುದರಿಂದ, ಆಹಾರ ಸಸ್ಯಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನಗಳನ್ನು ಮಾತ್ರ ಬಳಸಿ ಮತ್ತು ಕೊಯ್ಲು ಮಾಡುವ ಮೊದಲು ಲೇಬಲ್‌ನಲ್ಲಿನ ಕಾಯುವ ಅವಧಿಯನ್ನು ಪಾಲಿಸಿ.'
          : 'ಇದು ಆಹಾರ ಬೆಳೆಯಾಗಿರುವುದರಿಂದ, ನೈಸರ್ಗಿಕ ಆರೈಕೆ (ಬುಡಕ್ಕೆ ನೀರು, ಮಲ್ಚ್, ಗಾಳಿ ಸಂಚಾರ) ಬಳಸಿ ಮತ್ತು ಸೇವಿಸುವ ಮೊದಲು ತೊಳೆಯಿರಿ.'
        : hasProductOptions
          ? 'Because this is an edible crop, only use products explicitly labeled for food plants and follow the pre-harvest waiting period on the label before picking.'
          : 'Because this is an edible crop, favor gentle physical care (base watering, mulch, airflow) and wash harvested leaves or fruit with clean water.'
    );
  } else if (growingSetting === 'ornamental') {
    notes.push(
      isKn
        ? 'ಅಲಂಕಾರಿಕ ಹೂವು ಮತ್ತು ಪೊದೆಗಳಿಗೆ, ದಳಗಳು ಸುಡದಂತೆ ಮತ್ತು ಪರಾಗಸ್ಪರ್ಶಕಗಳು ಸುರಕ್ಷಿತವಾಗಿರಲು ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಬೇಡಿ.'
        : 'For ornamental flowers and shrubs, avoid applying oils or sprays to open blooms so petals are not scorched and pollinators stay protected.'
    );
  } else if (growingSetting === 'indoor') {
    notes.push(
      isKn
        ? 'ಒಳಾಂಗಣ ಸಸ್ಯಗಳಿಗೆ, ಬಾಧಿತ ಕುಂಡವನ್ನು ಇತರ ಸಸ್ಯಗಳಿಂದ ದೂರವಿಡಿ, ತಟ್ಟೆಯಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿ ಮತ್ತು ಯಾವುದೇ ಸಿಂಪಡಣೆಯನ್ನು ಹೊರಗೆ ನೆರಳಿನಲ್ಲಿ ಮಾಡಿ.'
        : 'For indoor houseplants, isolate affected pots away from other plants, check drainage saucers for standing water, and apply any treatments outdoors in a shaded, ventilated area.'
    );
  }

  if (trimmedLocation) {
    notes.push(
      isKn
        ? `${trimmedLocation} ಪ್ರದೇಶದ ಹವಾಮಾನ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳು ರೋಗ ಹರಡುವಿಕೆ ಹಾಗೂ ಅನುಮೋದಿತ ಉತ್ಪನ್ನಗಳ ಮೇಲೆ ಪರಿಣಾಮ ಬೀರುತ್ತವೆ—ಖರೀದಿಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಮಾರ್ಗದರ್ಶನ ಪರಿಶೀಲಿಸಿ.`
        : `Local weather and regulations in ${trimmedLocation} affect both disease spread and which garden products are permitted—check local guidance before buying treatments.`
    );
  }

  const extensionSuggestion = trimmedLocation
    ? isKn
      ? `${trimmedLocation} ಪ್ರದೇಶದಲ್ಲಿ ಲಕ್ಷಣಗಳು ಹೆಚ್ಚುತ್ತಿದ್ದರೆ ಅಥವಾ ಹಲವು ಗಿಡಗಳಿಗೆ ಹರಡುತ್ತಿದ್ದರೆ, ಹತ್ತಿರದ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ, ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.`
      : `If symptoms worsen or spread across multiple plants in ${trimmedLocation}, contact your nearest agricultural extension service, master gardener helpline, or local plant clinic for region-specific advice.`
    : isKn
      ? 'ಗಂಭೀರ ಅಥವಾ ವೇಗವಾಗಿ ಹರಡುವ ಸಮಸ್ಯೆಗಳಿಗೆ, ನಿಮ್ಮ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ, ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಪ್ರಮಾಣೀಕೃತ ಸಸ್ಯ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.'
      : 'For severe or fast-spreading problems, consult your local agricultural extension service, master gardener program, or a certified plant specialist.';

  return { notes, extensionSuggestion };
}

/**
 * Builds the Treatment and Care plan after a plant scan:
 * - Never presents visual findings as confirmed diagnoses
 * - Integrates verified crop-relevant care guidance from local datasets when matched
 * - Never invents medicine names, doses, spray schedules, or cure guarantees
 * - Suppresses unverified product suggestions and falls back to general care steps
 *   whenever verified treatment info is unavailable or the result is uncertain.
 */
export function buildTreatmentAndCarePlan({
  result,
  plantType = '',
  growingSetting = '',
  location = '',
  language = 'en',
}) {
  const isKn = language === 'kn';
  if (!result) {
    return {
      isUncertainResult: true,
      hasVerifiedTreatment: false,
      showVerifiedProducts: false,
      verifiedSourceLabel: '',
      cropGuidance: { matched: false, cropName: '', tips: [], monitorTip: '', sourceLabel: '' },
      generalCareFallback: [],
    };
  }

  const isHealthy = result.statusTone === 'healthy';
  const confidenceVal = Number(
    result.diseaseConfidence !== null && result.diseaseConfidence !== undefined
      ? result.diseaseConfidence
      : result.confidence ?? 0
  );
  const patternUncertain = /uncertain|unconfirmed|pattern|not clearly identified|ಅನಿಶ್ಚಿತ|ಸಂಭಾವ್ಯ ಎಲೆ ಚುಕ್ಕೆ/i.test(
    `${result.possibleDisease || ''} ${result.plantName || ''} ${result.confidenceLabel || ''}`
  );
  const isUncertainResult =
    Boolean(result.isDemo) ||
    Boolean(result.isUncertainResult) ||
    (isHealthy ? confidenceVal < 50 : confidenceVal < 55 || patternUncertain);

  const hasVerifiedDatasetMatch =
    Boolean(result.kaggleGrounding?.matched) ||
    Boolean(result.hasVerifiedTreatment) ||
    Boolean(result.isVerifiedDatabase);

  const hasVerifiedTreatment = isHealthy
    ? !isUncertainResult && !result.isDemo
    : !isUncertainResult && !result.isDemo && hasVerifiedDatasetMatch;

  const matchedCrop = findVerifiedCropGuide(plantType, result.plantName, language);
  const mappedEnvironment =
    growingSetting === 'indoor'
      ? 'greenhouse_indoor'
      : growingSetting === 'edible'
        ? 'open_field'
        : '';

  const cropDetails = matchedCrop
    ? buildCropGuideDetails({
        crop: matchedCrop,
        location,
        environment: mappedEnvironment,
        language,
      })
    : null;

  const cropGuidance = cropDetails
    ? {
        matched: true,
        cropName: cropDetails.localizedName || cropDetails.name,
        tips: (cropDetails.careTips || []).slice(0, 4),
        monitorTip: cropDetails.monitoring?.whenToMonitor || '',
        sourceLabel: `${CROP_GUIDE_DATA.sources.cropLibrary} · ${CROP_GUIDE_DATA.sources.soilHealth}`,
      }
    : {
        matched: false,
        cropName: '',
        tips: [],
        monitorTip: '',
        sourceLabel: '',
      };

  const rawProducts = Array.isArray(result.treatment?.productOptions)
    ? result.treatment.productOptions
    : [];

  const showVerifiedProducts =
    !isHealthy && hasVerifiedTreatment && !isUncertainResult && rawProducts.length > 0;

  const generalCareFallback = isKn
    ? [
        'ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡದೆ ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಸಸ್ಯದ ಬುಡಕ್ಕೆ (ಮಣ್ಣಿಗೆ) ಮಾತ್ರ ನೀರು ಹಾಕಿ.',
        'ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವ ಅಂತರ ಕಾಪಾಡಿ ಮತ್ತು ಅತಿಯಾದ ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿ.',
        'ತುಂಬಾ ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ತೆಗೆದು ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ (ಕಾಂಪೋಸ್ಟ್ ಮಾಡಬೇಡಿ) ಹಾಗೂ ಕತ್ತರಿಯನ್ನು ಆಲ್ಕೋಹಾಲ್‌ನಿಂದ ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
        'ಖಚಿತ ರೋಗ ಗುರುತಿಸುವಿಕೆ ಮತ್ತು ಸುರಕ್ಷಿತ ಕ್ರಮಗಳಿಗಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ ಅಥವಾ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.',
      ]
    : [
        'Water at the soil line early in the morning so foliage dries quickly rather than spraying leaves overhead.',
        'Maintain good spacing and airflow around the canopy, and make sure pots or beds drain without standing water.',
        'Prune only severely damaged leaves using clean pruners (wipe blades between plants) and discard trimmings in trash, not compost.',
        'Inspect lower leaf undersides every few days and consult a local agricultural advisor before applying any crop chemicals.',
      ];

  return {
    isUncertainResult,
    hasVerifiedTreatment,
    showVerifiedProducts,
    verifiedSourceLabel:
      result.kaggleGrounding?.sourceDataset ||
      cropGuidance.sourceLabel ||
      '',
    cropGuidance,
    generalCareFallback,
  };
}
