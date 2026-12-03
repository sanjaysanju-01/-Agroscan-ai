import { AiServiceError } from './aiClient.js';
import { searchKnowledgeBase } from './knowledgeBase.js';

function summarizeScanForPrompt(scanContext) {
  if (!scanContext || typeof scanContext !== 'object' || !scanContext.possibleDisease) {
    return null;
  }

  return {
    plantName: String(scanContext.plantName || 'Unknown plant'),
    possibleDisease: String(scanContext.possibleDisease || ''),
    confidence: Number.isFinite(Number(scanContext.confidence))
      ? Number(scanContext.confidence)
      : null,
    isClearImage: scanContext.isClearImage !== false,
    severity: String(scanContext.severity || ''),
    symptoms: Array.isArray(scanContext.symptoms) ? scanContext.symptoms.slice(0, 5) : [],
    immediateSteps: Array.isArray(scanContext.treatment?.immediateSteps)
      ? scanContext.treatment.immediateSteps.slice(0, 4)
      : [],
    lowRiskOptions: Array.isArray(scanContext.treatment?.lowRiskOptions)
      ? scanContext.treatment.lowRiskOptions.slice(0, 4)
      : [],
    productOptions: Array.isArray(scanContext.treatment?.productOptions)
      ? scanContext.treatment.productOptions.slice(0, 3)
      : [],
    safetyGuidance: scanContext.treatment?.safetyGuidance || null,
    preventionSteps: Array.isArray(scanContext.treatment?.preventionSteps)
      ? scanContext.treatment.preventionSteps.slice(0, 4)
      : [],
    kaggleGrounding: scanContext.kaggleGrounding || null,
  };
}

export function buildAssistantSystemPrompt({ scanSummary, kbReferenceText, language = 'en' }) {
  const scanSection = scanSummary
    ? `CURRENT PLANT SCAN CONTEXT (treat as a possible diagnosis / estimate, NOT a certainty):
${JSON.stringify(scanSummary, null, 2)}`
    : `NO PLANT SCAN IS CURRENTLY ACTIVE:
The user has not scanned or uploaded a leaf image yet. Answer general plant-care questions clearly, and NEVER pretend to have analyzed an image or seen their plant.`;

  const kbSection = kbReferenceText
    ? `\n\nSYNCED KAGGLE REFERENCE RECORDS:\n${kbReferenceText}`
    : '';

  const langRule =
    language === 'kn'
      ? `\n7. IMPORTANT LANGUAGE RULE: Reply completely in clear, natural Kannada (ಕನ್ನಡ) suitable for spoken text-to-speech, while keeping standard English/botanical plant or disease names in parentheses where helpful.`
      : '';

  return `You are PlantCare AI’s friendly, cautious voice and text assistant for home gardeners and farmers.

COMMUNICATION RULES:
1. Write in clear, spoken-friendly plain language (short paragraphs, 3 to 6 sentences unless more detail is asked) so answers sound natural when read aloud via text-to-speech.
2. When a scan context is present, refer to findings as a "possible diagnosis" or "visual estimate"—never claim certainty.
3. If no scan is present, answer general gardening/plant-care questions helpfully and invite them to use "Scan a Plant" if they want a photo checked, without ever claiming you inspected their plant.
4. Prioritize low-risk steps first (isolating affected potted plants, removing badly damaged leaves when appropriate, soil-line morning watering, airflow, sanitation).
5. If discussing fungicides or pesticides, mention only the active ingredient or product category at a high level. NEVER invent product dosages, mixing ratios, or guarantee a cure. Always remind the user to follow the product label and local regulations.
6. Include relevant safety reminders for people, pets, pollinators, and edible crops, and recommend a local agricultural extension service or plant specialist for severe or fast-spreading cases.${langRule}

${scanSection}${kbSection}`;
}

/**
 * Generates a cautious, context-aware grounded answer using the current scan result
 * and the synced Kaggle plant disease knowledge base when running with the local ML model.
 */
export function generateLocalGroundedReply({
  question,
  scanContext,
  knowledgeBase,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const q = String(question || '').trim();
  const qLower = q.toLowerCase();
  const scan = summarizeScanForPrompt(scanContext);

  const asksWhatWrong =
    /\b(what('?s| is) wrong|diagnos\w*|problem|disease|symptom\w*|what do you see|look like|serious|healthy)\b/i.test(
      qLower
    ) || /ಏನಾಗಿದೆ|ರೋಗ|ಲಕ್ಷಣ|ಸಮಸ್ಯೆ|ಆರೋಗ್ಯ/.test(q);
  const asksTreatment =
    /\b(treat\w*|cure|fix|help|do next|spray\w*|fungicide\w*|pesticide\w*|medicine|remedy|care|save)\b/i.test(
      qLower
    ) || /ಚಿಕಿತ್ಸೆ|ಔಷಧ|ಪರಿಹಾರ|ಆರೈಕೆ|ಸರಿಪಡಿಸ|ಸಿಂಪಡ/.test(q);
  const asksSafety =
    /\b(safe|safety|pet|pets|dog|dogs|cat|cats|bee|bees|pollinator|pollinators|child|children|kid|kids|people|eat|eating|edible|harvest|toxic)\b/i.test(
      qLower
    ) || /ಸುರಕ್ಷಿತ|ಸಾಕುಪ್ರಾಣಿ|ನಾಯಿ|ಬೆಕ್ಕು|ಜೇನು|ಮಕ್ಕಳ|ತಿನ್ನ|ಆಹಾರ/.test(q);
  const asksPrevention =
    /\b(prevent\w*|avoid|again|come back|return|spread\w*|water\w*|airflow|protect\w*)\b/i.test(
      qLower
    ) || /ತಡೆಯ|ಮರುಕಳಿಸ|ಹರಡ|ನೀರು|ಗಾಳಿ|ರಕ್ಷಿಸ/.test(q);

  if (!scan) {
    const kbMatches = searchKnowledgeBase(knowledgeBase, q, 2);
    const mentionsLeafScan =
      /this leaf|my leaf|this plant|photo|picture|scan/i.test(qLower) ||
      /ಈ ಎಲೆ|ನನ್ನ ಎಲೆ|ಫೋಟೋ|ಸ್ಕ್ಯಾನ್/.test(q);

    if (kbMatches.length > 0 && !mentionsLeafScan) {
      const top = kbMatches[0];
      return {
        answer: isKn
          ? `ನಾನು ಇನ್ನೂ ನಿಮ್ಮ ಸಸ್ಯದ ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿಲ್ಲ, ಆದ್ದರಿಂದ ನಮ್ಮ Kaggle ಸಸ್ಯ-ರೋಗ ಉಲ್ಲೇಖದಿಂದ ಸಾಮಾನ್ಯ ಮಾಹಿತಿ ನೀಡುತ್ತಿದ್ದೇನೆ. ${top.cropType} ಬೆಳೆಯ ${top.diseaseName} (${top.diseaseCategory}) ಸಮಸ್ಯೆಯಲ್ಲಿ ಕಂಡುಬರುವ ಸಾಮಾನ್ಯ ಲಕ್ಷಣಗಳು: ${top.symptoms}. ಕಡಿಮೆ-ಅಪಾಯದ ಆರೈಕೆ ${top.biologicalControl} ನಿಂದ ಪ್ರಾರಂಭವಾಗುತ್ತದೆ ಮತ್ತು ತಡೆಗಟ್ಟುವಿಕೆ ${top.preventionMethod} ಮೇಲೆ ಕೇಂದ್ರೀಕರಿಸುತ್ತದೆ. ಯಾವುದೇ ಉತ್ಪನ್ನ ಬಳಸುವಾಗ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಪಾಲಿಸಿ; ಡೋಸೇಜ್ ಅಂದಾಜಿಸಬೇಡಿ.`
          : `I have not analyzed a photo of your plant yet, so I am sharing general guidance from our Kaggle plant-disease reference. For ${top.cropType} ${top.diseaseName} (${top.diseaseCategory}), common visible clues include ${top.symptoms}. Low-risk care usually starts with ${top.biologicalControl}, and prevention focuses on ${top.preventionMethod}. If a product category such as ${top.chemicalControl} is considered, always follow the product label and local regulations—never guess dosages. You can also scan or upload a leaf photo above for a tailored visual estimate.`,
        usedScanContext: false,
        matchedRecords: kbMatches.map((r) => `${r.cropType}: ${r.diseaseName}`),
      };
    }

    if (mentionsLeafScan || asksWhatWrong) {
      return {
        answer: isKn
          ? 'ನಾನು ಇನ್ನೂ ಎಲೆಯ ಫೋಟೋವನ್ನು ವಿಶ್ಲೇಷಿಸಿಲ್ಲ, ಆದ್ದರಿಂದ ನಿಮ್ಮ ಸಸ್ಯಕ್ಕೆ ಏನಾಗಿದೆ ಎಂದು ಹೇಳಲು ಸಾಧ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಮೇಲಿನ “ಸಸ್ಯವನ್ನು ಸ್ಕ್ಯಾನ್ ಮಾಡಿ” ವಿಭಾಗದಲ್ಲಿ ಕ್ಯಾಮೆರಾ ತೆರೆಯಿರಿ ಅಥವಾ ಹಗಲು ಬೆಳಕಿನ ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ “ವಿಶ್ಲೇಷಿಸಿ” ಒತ್ತಿರಿ. ಅಷ್ಟರಲ್ಲಿ, ಚುಕ್ಕೆಗಳು ಹರಡುತ್ತಿದ್ದರೆ ಕುಂಡದ ಗಿಡವನ್ನು ದೂರವಿಡಿ ಮತ್ತು ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ.'
          : `I haven't analyzed a leaf photo yet, so I can't tell what might be affecting your plant. Tap "Open camera" or upload a clear daylight photo in the Scan a Plant section above and click Analyze first. In the meantime, if you see spreading spots or mold, you can isolate potted plants, water only at the soil line in the morning, and check the undersides of lower leaves.`,
        usedScanContext: false,
        matchedRecords: [],
      };
    }

    return {
      answer: isKn
        ? 'ನಾನು ಇನ್ನೂ ನಿಮ್ಮ ಸಸ್ಯದ ಫೋಟೋವನ್ನು ಪರಿಶೀಲಿಸಿಲ್ಲ, ಆದ್ದರಿಂದ ಸಾಮಾನ್ಯ ಸಸ್ಯ ಆರೈಕೆ ಸಲಹೆ ನೀಡುತ್ತಿದ್ದೇನೆ. ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕುವುದು, ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವ ಅಂತರ ಬಿಡುವುದು ಮತ್ತು ಹಾನಿಗೊಳಗಾದ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ತೆಗೆಯುವುದು ಬಹುತೇಕ ಎಲೆ ಸಮಸ್ಯೆಗಳನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ. ಫೋಟೋ ಆಧಾರಿತ ಅಂದಾಜಿಗಾಗಿ ಮೇಲಿನ ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ ಬಳಸಿ; ಗಂಭೀರ ಸಮಸ್ಯೆಗಳಿಗೆ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.'
        : `I haven't analyzed a plant photo yet, so here is general plant-care guidance. Most common leaf problems improve when you water directly at the soil in the morning, leave space between plants for airflow, and promptly trim away badly damaged lower leaves with clean pruners. If you would like a photo-based estimate, scan or upload a leaf image in the Plant Scanner above. For severe or rapidly spreading crop issues, consult your local agricultural extension service or a plant specialist.`,
      usedScanContext: false,
      matchedRecords: [],
    };
  }

  if (!scan.isClearImage) {
    return {
      answer: isKn
        ? 'ಕೊನೆಯ ಸ್ಕ್ಯಾನ್‌ನಲ್ಲಿ ಫೋಟೋ ಸ್ಪಷ್ಟವಾಗಿರಲಿಲ್ಲ, ಆದ್ದರಿಂದ ರೋಗ ಅಥವಾ ಚಿಕಿತ್ಸೆಯನ್ನು ಅಂದಾಜಿಸುವುದು ಸೂಕ್ತವಲ್ಲ. ದಯವಿಟ್ಟು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1 ಅಥವಾ 2 ಎಲೆಗಳು ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣುವ ಹತ್ತಿರದ ಫೋಟೋವನ್ನು ಮತ್ತೆ ತೆಗೆದು ವಿಶ್ಲೇಷಿಸಿ. ತುರ್ತು ಸಮಸ್ಯೆಗೆ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ ಅಥವಾ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.'
        : `Based on the last scan, the photo was too unclear to make a reliable possible diagnosis, so I should not guess a disease or treatment. Please retake or upload a bright, close-up daylight photo showing 1 or 2 leaves inside the scanner guide frame, then run Analyze again. For urgent or widespread plant damage, reach out to a local agricultural extension office or plant specialist.`,
      usedScanContext: true,
      matchedRecords: [],
    };
  }

  const confPart =
    scan.confidence !== null
      ? isKn
        ? ` (ಅಂದಾಜು ವಿಶ್ವಾಸ: ${scan.confidence}%)`
        : ` with an estimated confidence of ${scan.confidence}%`
      : '';

  if (asksSafety) {
    const sg = scan.safetyGuidance || {};
    return {
      answer: isKn
        ? `${scan.plantName} ಮೇಲಿನ ಈ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯಕ್ಕೆ (${scan.possibleDisease}) ಸುರಕ್ಷತೆಗೆ ಮೊದಲ ಆದ್ಯತೆ ನೀಡಿ. ${sg.people || 'ಎಲೆ ಕತ್ತರಿಸುವಾಗ ಕೈಗವಸು ಧರಿಸಿ ಮತ್ತು ನಂತರ ಕೈ ತೊಳೆಯಿರಿ.'} ${sg.pets || 'ಸಿಂಪಡಿಸಿದ ಎಲೆಗಳು ಒಣಗುವವರೆಗೆ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.'} ${sg.pollinators || 'ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಬೇಡಿ.'} ${sg.edibleCrops || 'ಆಹಾರ ಬೆಳೆಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಕೊಯ್ಲು ಕಾಯುವ ಅವಧಿಯನ್ನು ಪಾಲಿಸಿ.'}`
        : `For the current possible diagnosis (${scan.possibleDisease} on ${scan.plantName}), keep safety first. ${sg.people || 'Wear gloves when trimming damaged leaves and wash your hands afterward.'} ${sg.pets || 'Keep pets away from any treated foliage until completely dry.'} ${sg.pollinators || 'Never spray open flowers or during peak bee activity.'} ${sg.edibleCrops || 'For edible crops, confirm any product is labeled for food plants, follow the label pre-harvest wait time, and wash produce thoroughly.'}`,
      usedScanContext: true,
      matchedRecords: scan.kaggleGrounding?.matched
        ? [`${scan.kaggleGrounding.cropType}: ${scan.kaggleGrounding.diseaseName}`]
        : [],
    };
  }

  if (asksPrevention) {
    const prevText =
      scan.preventionSteps.length > 0
        ? scan.preventionSteps.slice(0, 3).join(' ')
        : isKn
          ? 'ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ, ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ ಮತ್ತು ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ.'
          : 'Water at the soil line in the morning, improve airflow between stems, and clear fallen leaves around the plant.';
    return {
      answer: isKn
        ? `${scan.plantName} ನಲ್ಲಿ ${scan.possibleDisease} ಮತ್ತೆ ಬರುವುದನ್ನು ಕಡಿಮೆ ಮಾಡಲು ಈ ತಡೆಗಟ್ಟುವ ಕ್ರಮಗಳನ್ನು ಪಾಲಿಸಿ: ${prevText} ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸುವುದರಿಂದ ಆರಂಭಿಕ ಲಕ್ಷಣಗಳನ್ನು ಬೇಗ ಗುರುತಿಸಬಹುದು.`
        : `To help reduce the chance of ${scan.possibleDisease} returning on ${scan.plantName}, focus on preventive habits: ${prevText} Checking the undersides of lower leaves twice a week helps you catch early spots before they spread.`,
      usedScanContext: true,
      matchedRecords: scan.kaggleGrounding?.matched
        ? [`${scan.kaggleGrounding.cropType}: ${scan.kaggleGrounding.diseaseName}`]
        : [],
    };
  }

  if (asksTreatment && !asksWhatWrong) {
    const immediate =
      scan.immediateSteps[0] ||
      (isKn
        ? 'ಬಾಧಿತ ಕುಂಡದ ಗಿಡವನ್ನು ಪ್ರತ್ಯೇಕಿಸಿ ಮತ್ತು ಹೆಚ್ಚು ಹಾನಿಗೊಳಗಾದ ಎಲೆಗಳನ್ನು ಶುದ್ಧವಾಗಿ ತೆಗೆಯಿರಿ.'
        : 'Isolate affected potted plants and remove badly damaged leaves cleanly.');
    const lowRisk =
      scan.lowRiskOptions[0] ||
      (isKn
        ? 'ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ ಮತ್ತು ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ.'
        : 'Water at the soil line in the morning and improve airflow around the plant.');
    const product = scan.productOptions[0];
    const productSentence = product
      ? isKn
        ? `ಕಡಿಮೆ-ಅಪಾಯದ ಕ್ರಮಗಳು ಸಾಕಾಗದಿದ್ದರೆ, ${product.category} ವರ್ಗವನ್ನು ಪರಿಗಣಿಸಬಹುದು—${product.highLevelUse} ಯಾವುದೇ ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ತಪ್ಪದೇ ಪಾಲಿಸಿ; ಡೋಸೇಜ್ ಅಂದಾಜಿಸಬೇಡಿ ಮತ್ತು ಇದು ಸಂಪೂರ್ಣ ಗುಣಪಡಿಸುವ ಖಾತರಿ ನೀಡುವುದಿಲ್ಲ.`
        : `If low-risk care is not enough, a category sometimes used is ${product.category}—${product.highLevelUse} Always follow the exact product label and local regulations, and never guess dosages, as no product guarantees a cure.`
      : isKn
        ? 'ಈಗ ಯಾವುದೇ ಶಿಲೀಂಧ್ರನಾಶಕ ಅಥವಾ ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆ ಶಿಫಾರಸು ಮಾಡಲಾಗಿಲ್ಲ; ನಿಯಮಿತ ನೀರು ಮತ್ತು ಗಾಳಿ ಸಂಚಾರ ಸಾಕು.'
        : 'No fungicide or chemical spray is recommended right now; stick to gentle watering, airflow, and clean tools.';

    return {
      answer: isKn
        ? `${scan.plantName} ಸಸ್ಯದ ಈ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯಕ್ಕೆ (${scan.possibleDisease}) ತಕ್ಷಣದ ಮತ್ತು ಕಡಿಮೆ-ಅಪಾಯದ ಕ್ರಮಗಳಿಂದ ಪ್ರಾರಂಭಿಸಿ. ಮೊದಲು, ${immediate} ನಂತರ, ${lowRisk} ${productSentence} ಸಾಕುಪ್ರಾಣಿಗಳು ಮತ್ತು ಜೇನುನೊಣಗಳನ್ನು ಸುರಕ್ಷಿತವಾಗಿಡಿ; ತೀವ್ರ ಪ್ರಕರಣಗಳಲ್ಲಿ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.`
        : `For this possible diagnosis of ${scan.possibleDisease} on ${scan.plantName}, start with immediate and low-risk steps rather than assuming certainty. First, ${immediate} Next, ${lowRisk} ${productSentence} Also keep pets and pollinators away from any spray and check edible-crop labels carefully. If symptoms worsen, contact a local agricultural extension service or plant specialist.`,
      usedScanContext: true,
      matchedRecords: scan.kaggleGrounding?.matched
        ? [`${scan.kaggleGrounding.cropType}: ${scan.kaggleGrounding.diseaseName}`]
        : [],
    };
  }

  if (asksWhatWrong) {
    const symptomList =
      scan.symptoms.length > 0
        ? scan.symptoms.slice(0, 3).join('; ')
        : isKn
          ? 'ಚಿತ್ರದಲ್ಲಿ ಕಂಡುಬಂದ ಎಲೆಯ ಮೇಲ್ಮೈ ಬದಲಾವಣೆಗಳು'
          : 'leaf surface changes seen in the image';
    const nextStep =
      scan.immediateSteps[0] ||
      (isKn
        ? 'ಹತ್ತಿರದ ಎಲೆಗಳನ್ನು ಗಮನಿಸಿ ಮತ್ತು ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ.'
        : 'Keep an eye on nearby leaves and water only at the soil line.');
    return {
      answer: isKn
        ? `ಸ್ಕ್ಯಾನರ್ ${scan.plantName} ಸಸ್ಯದಲ್ಲಿ ${scan.possibleDisease} ಎಂಬ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯವನ್ನು ತೋರಿಸಿದೆ${confPart}. ಪೋಷಕಾಂಶದ ಕೊರತೆ ಅಥವಾ ಇತರ ಚುಕ್ಕೆಗಳೂ ಇದೇ ರೀತಿ ಕಾಣಬಹುದಾದ್ದರಿಂದ ಇದು ಖಚಿತತೆಯಲ್ಲ, ಕೇವಲ ಅಂದಾಜು ಮಾತ್ರ. ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಬೇಕಾದ ಮುಖ್ಯ ಲಕ್ಷಣಗಳು: ${symptomList}. ಮೊದಲ ಹೆಜ್ಜೆಯಾಗಿ: ${nextStep} ಚಿಕಿತ್ಸೆಯ ಬಗ್ಗೆ ತಿಳಿಯಲು “ಇದಕ್ಕೆ ಹೇಗೆ ಚಿಕಿತ್ಸೆ ನೀಡಬೇಕು?” ಎಂದು ಕೇಳಿ.`
        : `The scanner found a possible diagnosis of ${scan.possibleDisease} on ${scan.plantName}${confPart}. This is an estimate rather than a certainty because nutrient stress or look-alike spots can resemble disease. Key clues to verify in person include: ${symptomList}. A good first step is: ${nextStep} If you would like treatment or safety details, just ask how to treat it.`,
      usedScanContext: true,
      matchedRecords: scan.kaggleGrounding?.matched
        ? [`${scan.kaggleGrounding.cropType}: ${scan.kaggleGrounding.diseaseName}`]
        : [],
    };
  }

  const lowRiskFallback =
    scan.lowRiskOptions[0] ||
    (isKn
      ? 'ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ ಮತ್ತು ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ.'
      : 'Water at the soil line in the morning and improve airflow.');
  return {
    answer: isKn
      ? `ನಿಮ್ಮ ಸ್ಕ್ಯಾನ್ ಮಾಡಿದ ${scan.plantName} ಕುರಿತು (ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ: ${scan.possibleDisease}${confPart}), ಫೋಟೋ ತಪಾಸಣೆ ಕೇವಲ ಅಂದಾಜು ಎಂಬುದನ್ನು ನೆನಪಿಡಿ. ಕಡಿಮೆ-ಅಪಾಯದ ಆರೈಕೆ: ${lowRiskFallback} ಯಾವುದೇ ಉತ್ಪನ್ನ ಬಳಸಿದರೆ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಪಾಲಿಸಿ; ಗಂಭೀರ ಪ್ರಕರಣಗಳಿಗೆ ಸ್ಥಳೀಯ ಕೃಷಿ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.`
      : `Regarding your scanned ${scan.plantName} (possible diagnosis: ${scan.possibleDisease}${confPart}), remember that photo screening is only an estimate. Recommended low-risk care includes: ${lowRiskFallback} If you consider any garden product, follow the product label and local regulations without guessing dosages, protect people, pets, and pollinators, and consult a local agricultural extension service for serious cases.`,
    usedScanContext: true,
    matchedRecords: scan.kaggleGrounding?.matched
      ? [`${scan.kaggleGrounding.cropType}: ${scan.kaggleGrounding.diseaseName}`]
      : [],
  };
}

/**
 * Answers a plant-care voice/text question using either the configured cloud LLM
 * (OpenAI / Gemini) or the grounded local Kaggle ML + Knowledge Base responder.
 */
export async function answerPlantCareQuestion({
  config,
  question,
  history = [],
  scanContext = null,
  language = 'en',
  knowledgeBase = null,
  fetchImpl = fetch,
}) {
  const isKn = language === 'kn';
  const trimmedQuestion = String(question || '').trim();
  if (!trimmedQuestion) {
    throw new AiServiceError(
      isKn
        ? 'ದಯವಿಟ್ಟು ಸಸ್ಯ ಆರೈಕೆ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮಾತನಾಡಿ.'
        : 'Please enter or speak a plant-care question.',
      400,
      'EMPTY_QUESTION'
    );
  }
  if (trimmedQuestion.length > 1000) {
    throw new AiServiceError(
      isKn
        ? 'ಪ್ರಶ್ನೆ ತುಂಬಾ ಉದ್ದವಾಗಿದೆ (ಗರಿಷ್ಠ 1000 ಅಕ್ಷರಗಳು).'
        : 'Question is too long (maximum 1000 characters).',
      400,
      'QUESTION_TOO_LONG'
    );
  }

  if (config.provider === 'local-kaggle-ml' || !config.isConfigured) {
    if (!config.isConfigured && !knowledgeBase?.loaded && !scanContext) {
      throw new AiServiceError(
        isKn
          ? 'ಸರ್ವರ್‌ನಲ್ಲಿ AI ಸಹಾಯಕ ಸೇವೆ ಸಿದ್ಧವಾಗಿಲ್ಲ.'
          : 'The AI assistant service is not configured on the server right now.',
        503,
        'ASSISTANT_UNAVAILABLE'
      );
    }
    const localReply = generateLocalGroundedReply({
      question: trimmedQuestion,
      scanContext,
      knowledgeBase,
      language,
    });
    return {
      answer: localReply.answer,
      provider: config.provider === 'local-kaggle-ml' ? 'local-kaggle-ml' : 'kaggle-knowledge-base',
      usedScanContext: localReply.usedScanContext,
      matchedRecords: localReply.matchedRecords,
    };
  }

  const scanSummary = summarizeScanForPrompt(scanContext);
  const kbMatches = searchKnowledgeBase(
    knowledgeBase,
    `${scanSummary?.plantName || ''} ${scanSummary?.possibleDisease || ''} ${trimmedQuestion}`,
    5
  );
  const kbReferenceText = kbMatches
    .map(
      (r) =>
        `- ${r.cropType} | ${r.diseaseName} (${r.diseaseCategory}): Symptoms=${r.symptoms}; Bio/Low-risk=${r.biologicalControl}; Category=${r.chemicalControl}; Prevention=${r.preventionMethod}`
    )
    .join('\n');

  const systemPrompt = buildAssistantSystemPrompt({ scanSummary, kbReferenceText, language });

  const safeHistory = Array.isArray(history)
    ? history
        .slice(-6)
        .filter((m) => m && (m.role === 'user' || m.role === 'assistant') && typeof m.text === 'string')
        .map((m) => ({
          role: m.role,
          text: m.text.trim().slice(0, 600),
        }))
    : [];

  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 30000);

  try {
    if (config.provider === 'gemini') {
      const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(
        config.model
      )}:generateContent`;

      const contents = [
        ...safeHistory.map((m) => ({
          role: m.role === 'assistant' ? 'model' : 'user',
          parts: [{ text: m.text }],
        })),
        { role: 'user', parts: [{ text: trimmedQuestion }] },
      ];

      const response = await fetchImpl(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-goog-api-key': config.geminiApiKey,
        },
        signal: controller.signal,
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: systemPrompt }] },
          contents,
          generationConfig: { temperature: 0.35 },
        }),
      });

      if (!response.ok) {
        throw new AiServiceError(
          `Assistant service returned HTTP ${response.status}. Please try again.`,
          response.status === 429 ? 429 : 502,
          'ASSISTANT_UPSTREAM_ERROR'
        );
      }

      const data = await response.json();
      const answer = String(data?.candidates?.[0]?.content?.parts?.[0]?.text || '').trim();
      if (!answer) {
        throw new AiServiceError('The assistant returned an empty answer.', 502, 'EMPTY_ANSWER');
      }

      return {
        answer,
        provider: 'gemini',
        usedScanContext: Boolean(scanSummary),
        matchedRecords: kbMatches.map((r) => `${r.cropType}: ${r.diseaseName}`),
      };
    }

    // OpenAI / OpenAI-compatible chat endpoint
    const response = await fetchImpl(`${config.openaiBaseUrl}/chat/completions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${config.openaiApiKey}`,
      },
      signal: controller.signal,
      body: JSON.stringify({
        model: config.model,
        temperature: 0.35,
        messages: [
          { role: 'system', content: systemPrompt },
          ...safeHistory.map((m) => ({ role: m.role, content: m.text })),
          { role: 'user', content: trimmedQuestion },
        ],
      }),
    });

    if (!response.ok) {
      throw new AiServiceError(
        `Assistant service returned HTTP ${response.status}. Please try again.`,
        response.status === 429 ? 429 : 502,
        'ASSISTANT_UPSTREAM_ERROR'
      );
    }

    const data = await response.json();
    const answer = String(data?.choices?.[0]?.message?.content || '').trim();
    if (!answer) {
      throw new AiServiceError('The assistant returned an empty answer.', 502, 'EMPTY_ANSWER');
    }

    return {
      answer,
      provider: config.provider,
      usedScanContext: Boolean(scanSummary),
      matchedRecords: kbMatches.map((r) => `${r.cropType}: ${r.diseaseName}`),
    };
  } catch (error) {
    if (error instanceof AiServiceError) throw error;
    if (error?.name === 'AbortError') {
      throw new AiServiceError('The assistant request timed out. Please retry.', 504, 'AI_TIMEOUT');
    }
    throw new AiServiceError(
      'Could not reach the assistant service right now. Please try again.',
      502,
      'AI_NETWORK_ERROR'
    );
  } finally {
    clearTimeout(timeoutId);
  }
}
