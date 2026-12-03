import { CROP_GUIDE_DATA } from '../data/cropGuideData.js';

const CROP_KN_NAMES = {
  apple: 'ಸೇಬು (Apple)',
  banana: 'ಬಾಳೆ (Banana)',
  barley: 'ಬಾರ್ಲಿ (Barley)',
  cabbage: 'ಎಲೆಕೋಸು (Cabbage)',
  canola: 'ಕ್ಯಾನೋಲಾ / ಸಾಸಿವೆ ಜಾತಿ (Canola)',
  carrot: 'ಕ್ಯಾರೆಟ್ (Carrot)',
  cauliflower: 'ಹೂಕೋಸು (Cauliflower)',
  chickpea: 'ಕಡಲೆ (Chickpea)',
  chili: 'ಮೆಣಸಿನಕಾಯಿ (Chili)',
  citrus: 'ನಿಂಬೆ / ಕಿತ್ತಳೆ ವರ್ಗ (Citrus)',
  cocoa: 'ಕೋಕೋ (Cocoa)',
  coffee: 'ಕಾಫಿ (Coffee)',
  cotton: 'ಹತ್ತಿ (Cotton)',
  cucumber: 'ಸೌತೆಕಾಯಿ (Cucumber)',
  eggplant: 'ಬದನೆಕಾಯಿ (Eggplant)',
  garlic: 'ಬೆಳ್ಳುಳ್ಳಿ (Garlic)',
  grapes: 'ದ್ರಾಕ್ಷಿ (Grapes)',
  groundnut: 'ಶೇಂಗಾ / ನೆಲಗಡಲೆ (Groundnut)',
  guava: 'ಪೇರಲೆ / ಸೀಬೆ (Guava)',
  lentil: 'ಮಸೂರ್ ಬೇಳೆ (Lentil)',
  maize: 'ಮೆಕ್ಕೆಜೋಳ (Maize)',
  mango: 'ಮಾವು (Mango)',
  millet: 'ಸಿರಿಧಾನ್ಯ / ಸಜ್ಜೆ-ರಾಗಿ ವರ್ಗ (Millet)',
  'mung bean': 'ಹೆಸರುಕಾಳು (Mung Bean)',
  okra: 'ಬೆಂಡೆಕಾಯಿ (Okra)',
  onion: 'ಈರುಳ್ಳಿ (Onion)',
  pea: 'ಬಟಾಣಿ (Pea)',
  pomegranate: 'ದಾಳಿಂಬೆ (Pomegranate)',
  potato: 'ಆಲೂಗಡ್ಡೆ (Potato)',
  rice: 'ಭತ್ತ (Rice)',
  sorghum: 'ಜೋಳ (Sorghum)',
  soybean: 'ಸೋಯಾಬೀನ್ (Soybean)',
  sugarcane: 'ಕಬ್ಬು (Sugarcane)',
  sunflower: 'ಸೂರ್ಯಕಾಂತಿ (Sunflower)',
  tea: 'ಚಹಾ (Tea)',
  tomato: 'ಟೊಮೇಟೊ (Tomato)',
  wheat: 'ಗೋಧಿ (Wheat)',
};

const CATEGORY_KN = {
  fungal: 'ಶಿಲೀಂಧ್ರ (Fungal)',
  bacterial: 'ಬ್ಯಾಕ್ಟೀರಿಯಾ (Bacterial)',
  viral: 'ವೈರಸ್ (Viral)',
  'fungal/oomycete': 'ಶಿಲೀಂಧ್ರ / ಓಮೈಸೀಟ್ (Fungal/Oomycete)',
};

const PART_KN = {
  leaves: 'ಎಲೆಗಳು (Leaves)',
  stem: 'ಕಾಂಡ (Stem)',
  roots: 'ಬೇರುಗಳು (Roots)',
  fruit: 'ಹಣ್ಣು / ಕಾಯಿ (Fruit)',
  flowers: 'ಹೂವುಗಳು (Flowers)',
  panicle: 'ತೆನೆ / ಹೂಗೊಂಚಲು (Panicle)',
  ear: 'ತೆನೆ (Ear)',
  tassel: 'ಗರಿ (Tassel)',
  shoot: 'ಕುಡಿ (Shoot)',
  tuber: 'ಗೆಡ್ಡೆ (Tuber)',
  pods: 'ಕಾಯಿ / ಶೇಂಗಾ (Pods)',
  'whole plant': 'ಸಂಪೂರ್ಣ ಗಿಡ (Whole plant)',
};

export function getLocalizedCropName(cropName, language = 'en') {
  if (!cropName) return '';
  if (language !== 'kn') return cropName;
  const key = String(cropName).toLowerCase().trim();
  return CROP_KN_NAMES[key] || cropName;
}

export function localizeDiseaseCategory(category, language = 'en') {
  if (language !== 'kn') return category;
  const key = String(category || '').toLowerCase().trim();
  return CATEGORY_KN[key] || category;
}

export function localizePlantParts(partsStr, language = 'en') {
  const rawParts = String(partsStr || '')
    .split(',')
    .map((p) => p.trim())
    .filter(Boolean);
  if (language !== 'kn') return rawParts;
  return rawParts.map((part) => PART_KN[part.toLowerCase()] || part);
}

export function getAllCropGuides() {
  return CROP_GUIDE_DATA.crops;
}

export function getCropGuideById(cropId) {
  if (!cropId) return null;
  const norm = String(cropId).toLowerCase().trim();
  return (
    CROP_GUIDE_DATA.crops.find(
      (crop) => crop.id === norm || crop.name.toLowerCase() === norm
    ) || null
  );
}

export function searchCropGuides(query = '', language = 'en') {
  const q = String(query || '').trim().toLowerCase();
  const crops = CROP_GUIDE_DATA.crops;
  if (!q) return crops;

  return crops
    .map((crop) => {
      const enName = crop.name.toLowerCase();
      const knName = (CROP_KN_NAMES[enName] || '').toLowerCase();
      const problemText = crop.problems
        .map((p) => `${p.diseaseName} ${p.symptoms} ${p.diseaseCategory}`)
        .join(' ')
        .toLowerCase();

      let score = 0;
      if (enName === q || knName.includes(q)) score += 10;
      if (enName.startsWith(q)) score += 6;
      if (enName.includes(q) || knName.includes(q)) score += 4;
      if (problemText.includes(q)) score += 1;

      return { crop, score };
    })
    .filter((entry) => entry.score > 0)
    .sort((a, b) => b.score - a.score || a.crop.name.localeCompare(b.crop.name))
    .map((entry) => entry.crop);
}

export function getSoilDatasetSummary() {
  return {
    totalRows: CROP_GUIDE_DATA.soilTotalRows,
    source: CROP_GUIDE_DATA.sources.soilHealth,
    summary: CROP_GUIDE_DATA.soilSummary,
  };
}

function buildCareTipsFromCrop(crop, language = 'en') {
  const isKn = language === 'kn';
  const corpus = crop.problems
    .map((p) => `${p.biologicalControl} ${p.preventionMethod} ${p.symptoms} ${p.affectedPlantPart}`)
    .join(' ')
    .toLowerCase();

  const tips = [];

  if (/airflow|spacing|dense|canopy|prun|shade/i.test(corpus)) {
    tips.push(
      isKn
        ? 'ಸಸ್ಯಗಳ ನಡುವೆ ಗಾಳಿಯಾಡುವ ಅಂತರ ಕಾಪಾಡಿ; ದಟ್ಟವಾದ ಎಲೆ/ಕೊಂಬೆಗಳನ್ನು ಅಗತ್ಯವಿದ್ದಂತೆ ಕತ್ತರಿಸಿ ತೇವಾಂಶ ಕಡಿಮೆ ಮಾಡಿ.'
        : 'Maintain good plant spacing and light canopy airflow—this crop’s reference records warn against dense foliage trapping moisture.'
    );
  }

  if (/overhead|wet|splash|moisture|drainage|mulch/i.test(corpus)) {
    tips.push(
      isKn
        ? 'ಮೇಲಿನಿಂದ ನೀರು ಸಿಂಪಡಿಸುವ ಬದಲು ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ, ನೀರು ನಿಲ್ಲದಂತೆ ಬಸಿದುಹೋಗುವಿಕೆ ಗಮನಿಸಿ.'
        : 'Water at the root zone in the morning rather than wetting leaves overhead, and verify soil drains cleanly without pooling.'
    );
  }

  if (/rotat|residue|debris|fallen|clean seed|seedling|sett|nursery|graft/i.test(corpus)) {
    tips.push(
      isKn
        ? 'ಬೆಳೆ ಬದಲಾವಣೆ (crop rotation) ಅನುಸರಿಸಿ, ರೋಗಮುಕ್ತ ಬೀಜ/ಸಸಿಗಳನ್ನು ಬಳಸಿ ಮತ್ತು ಬಿದ್ದ ಎಲೆ/ಕಸವನ್ನು ಸ್ವಚ್ಛವಾಗಿಡಿ.'
        : 'Start with clean, certified seed or nursery stock, rotate away from the same crop family across seasons, and clear fallen plant debris.'
    );
  }

  if (/nitrogen|nutrition|fertilizer/i.test(corpus)) {
    tips.push(
      isKn
        ? 'ಅತಿಯಾದ ಸಾರಜನಕ (Nitrogen) ಗೊಬ್ಬರವನ್ನು ತಪ್ಪಿಸಿ ಸಮತೋಲಿತ ಪೋಷಕಾಂಶ ನೀಡಿ (ಹೆಚ್ಚು ಸಾರಜನಕ ಎಲೆ ರೋಗಗಳಿಗೆ ದಾರಿ ಮಾಡಬಹುದು).'
        : 'Keep fertilization balanced and avoid excessive nitrogen—reference prevention notes link lush, over-fertilized growth to higher leaf-disease pressure.'
    );
  }

  if (/vector|whitefly|leafhopper|aphid|insect/i.test(corpus)) {
    tips.push(
      isKn
        ? 'ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಬಿಳಿನೊಣ, ಜಿಗಿಹುಳು ಅಥವಾ ರಸ ಹೀರುವ ಕೀಟಗಳಿವೆಯೇ ಎಂದು ನಿಯಮಿತವಾಗಿ ಗಮನಿಸಿ (ಇವು ವೈರಸ್ ಹರಡಬಹುದು).'
        : 'Watch early for sap-sucking insects (such as whiteflies or leafhoppers), which can carry viral diseases listed for this crop.'
    );
  }

  if (tips.length === 0) {
    tips.push(
      isKn
        ? 'ಬೆಳಿಗ್ಗೆ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ, ಸಸ್ಯಗಳ ನಡುವೆ ಗಾಳಿ ಸಂಚಾರವಿರುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ ಮತ್ತು ಹಳೆಯ ಎಲೆಗಳನ್ನು ನಿಯಮಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.'
        : 'Water consistently at the soil line in the morning, keep spacing airy, and inspect foliage regularly for early spots or discoloration.'
    );
  }

  return tips;
}

function buildSoilChecksForCrop(crop, language = 'en') {
  const isKn = language === 'kn';
  const corpus = crop.problems
    .map((p) => `${p.diseaseName} ${p.affectedPlantPart} ${p.preventionMethod} ${p.biologicalControl}`)
    .join(' ')
    .toLowerCase();

  const healthy = CROP_GUIDE_DATA.soilSummary.Healthy;
  const highStress = CROP_GUIDE_DATA.soilSummary['High Stress'];

  const checks = [
    isKn
      ? `ಮಣ್ಣಿನ ತೇವಾಂಶ ಮತ್ತು ನೀರು ಬಸಿದುಹೋಗುವಿಕೆ: ಮೇಲ್ಮೈಯ 1–2 ಇಂಚು ಮಣ್ಣನ್ನು ಮುಟ್ಟಿ ನೋಡಿ (Plant-Health ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ ಆರೋಗ್ಯಕರ ಸಸ್ಯಗಳ ಸರಾಸರಿ ತೇವಾಂಶ ${healthy.moisture.avg}%, ಅತಿಯಾದ ಒತ್ತಡದಲ್ಲಿ ${highStress.moisture.avg}%).`
      : `Topsoil moisture & drainage: Feel the top 1–2 inches before watering (in ${CROP_GUIDE_DATA.sources.soilHealth}, Healthy rows averaged ${healthy.moisture.avg}% moisture vs. ${highStress.moisture.avg}% in High Stress rows).`,
    isKn
      ? `ಮಣ್ಣಿನ pH ಮಟ್ಟ: ಸರಳ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಕಿಟ್ ಅಥವಾ ಸ್ಥಳೀಯ ಕೃಷಿ ಕೇಂದ್ರದಲ್ಲಿ pH ಪರಿಶೀಲಿಸಿ (ಡೇಟಾಸೆಟ್ ವ್ಯಾಪ್ತಿ ${healthy.ph.min}–${healthy.ph.max}, ಸರಾಸರಿ ${healthy.ph.avg}).`
      : `Soil pH check: Test pH with a soil meter or local extension lab (plant-health dataset observed pH ${healthy.ph.min}–${healthy.ph.max}, avg ${healthy.ph.avg}).`,
    isKn
      ? `ಪೋಷಕಾಂಶ ಸಮತೋಲನ (N, P, K): ಸಸ್ಯಗಳ ಹಳದಿಯಾಗುವಿಕೆ ಅಥವಾ ಕುಂಠಿತ ಬೆಳವಣಿಗೆ ಕಂಡರೆ ನೈಟ್ರೋಜನ್ (${healthy.n.min}–${healthy.n.max} ಆರೋಗ್ಯಕರ ವ್ಯಾಪ್ತಿ) ಮತ್ತು ಮೂಲ ಪೋಷಕಾಂಶಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.`
      : `Macronutrient balance (N, P, K): Nutrient deficits can mimic leaf disease; in the soil dataset, Healthy samples showed Nitrogen ${healthy.n.min}–${healthy.n.max} (avg ${healthy.n.avg}).`,
  ];

  if (/root|wilt|panama|rot|tuber|soil/i.test(corpus)) {
    checks.unshift(
      isKn
        ? 'ಬೇರು ಮತ್ತು ಬುಡದ ತೇವಾಂಶ ಪರಿಶೀಲನೆ: ಈ ಬೆಳೆಯ ದಾಖಲೆಗಳಲ್ಲಿ ಬೇರು/ಬಾಡುವಿಕೆ (wilt / root rot) ಸಮಸ್ಯೆ ಇರುವುದರಿಂದ ನೀರು ನಿಲ್ಲುವ ಮಣ್ಣು, ಕೆಟ್ಟ ವಾಸನೆ ಅಥವಾ ಬೇರು ಕೊಳೆಯುವಿಕೆಯನ್ನು ಮೊದಲು ಪರಿಶೀಲಿಸಿ.'
        : 'Root-zone drainage & wilt check: Reference records for this crop include root/wilt issues—check for waterlogged soil, compaction, or darkened root/collar tissue.'
    );
  }

  return checks;
}

function buildMonitoringAndPhotoAdvice(crop, language = 'en') {
  const isKn = language === 'kn';
  const allParts = new Set();
  for (const p of crop.problems) {
    for (const part of localizePlantParts(p.affectedPlantPart, 'en')) {
      allParts.add(part);
    }
  }
  const partList = Array.from(allParts);
  const localizedParts = localizePlantParts(partList.join(', '), language);

  const whenToMonitor = isKn
    ? 'ವಾರಕ್ಕೆ 2 ಬಾರಿ, ವಿಶೇಷವಾಗಿ ಮಳೆ, ಮಂಜು ಅಥವಾ ಬಿಸಿ-ತೇವಾಂಶದ ಹವಾಮಾನದ ನಂತರ ಗಿಡವನ್ನು ಪರಿಶೀಲಿಸಿ.'
    : 'Check plants twice a week—and especially after rain, overhead splash, or warm humid periods when foliar issues spread fastest.';

  const whatToPhotograph = [];
  if (partList.some((p) => /leaf|leaves|whole plant/i.test(p))) {
    whatToPhotograph.push(
      isKn
        ? 'ಕೆಳಗಿನ ಹಳೆಯ ಎಲೆಗಳ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗದಲ್ಲಿ ಚುಕ್ಕೆಗಳು, ಹಳದಿ ಅಂಚು ಅಥವಾ ಬೂದಿ ಪದರವನ್ನು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಹತ್ತಿರದಿಂದ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'Photograph 1–2 affected leaves up close in natural daylight (checking both upper surfaces and undersides of older lower leaves).'
    );
  }
  if (partList.some((p) => /stem|shoot|roots|tuber/i.test(p))) {
    whatToPhotograph.push(
      isKn
        ? 'ಕಾಂಡದ ಬುಡ, ಮಚ್ಚೆಗಳು ಅಥವಾ ಹಠಾತ್ ಬಾಡುವಿಕೆ ಕಂಡ ಭಾಗಗಳ ಸ್ಪಷ್ಟ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'Also photograph stem bases, discoloration near the soil line, or sudden wilting shoots if visible.'
    );
  }
  if (partList.some((p) => /fruit|pods|flowers|panicle|ear/i.test(p))) {
    whatToPhotograph.push(
      isKn
        ? 'ಕಾಯಿ, ಹಣ್ಣು ಅಥವಾ ಹೂಗೊಂಚಲಿನಲ್ಲಿ ಕುಗ್ಗಿದ ಮಚ್ಚೆಗಳು ಅಥವಾ ಕೊಳೆಯುವಿಕೆ ಕಂಡರೆ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ (ಸಸ್ಯ ಸ್ಕ್ಯಾನರ್ ಮುಖ್ಯವಾಗಿ ಎಲೆಗಳಿಗಾಗಿ ವಿನ್ಯಾಸಗೊಂಡಿದೆ).'
        : 'Note any lesions on fruits, pods, or flower clusters—keep in mind the AI leaf scanner focuses best on clear close-up leaf photos.'
    );
  }

  if (whatToPhotograph.length === 0) {
    whatToPhotograph.push(
      isKn
        ? 'ಸಹಜ ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ 1–2 ಎಲೆಗಳು ಫ್ರೇಮ್ ತುಂಬುವಂತೆ ಹತ್ತಿರದ ಫೋಟೋ ತೆಗೆಯಿರಿ.'
        : 'Take a close-up photo of 1–2 leaves filling the frame in natural daylight.'
    );
  }

  return {
    affectedParts: localizedParts,
    whenToMonitor,
    whatToPhotograph,
  };
}

function buildLocationAndEnvironmentNotes({ location = '', environment = '', language = 'en' }) {
  const isKn = language === 'kn';
  const notes = [];
  const trimmedLoc = String(location || '').trim();

  if (environment === 'open_field') {
    notes.push(
      isKn
        ? 'ತೆರೆದ ಹೊಲ / ತೋಟದ ಮಡಿ: ಮಳೆ ಹನಿಗಳಿಂದ ಮಣ್ಣು ಎಲೆಗಳಿಗೆ ಸಿಡಿಯದಂತೆ ಮಲ್ಚ್ ಹಾಕಿ ಮತ್ತು ಮಳೆ ನಂತರ ತೇವಾಂಶ ನಿಲ್ಲದಂತೆ ಬಸಿಗಾಲುವೆ ಸರಿಪಡಿಸಿ.'
        : 'Open field / garden bed: Use organic mulch to reduce rain-splash onto lower leaves and check drainage channels after heavy rain.'
    );
  } else if (environment === 'container_raised') {
    notes.push(
      isKn
        ? 'ಕುಂಡ / ಎತ್ತರಿಸಿದ ಮಡಿ: ಕೆಳಗಿನ ರಂಧ್ರಗಳಲ್ಲಿ ನೀರು ಸರಾಗವಾಗಿ ಹೊರಹೋಗುತ್ತಿದೆಯೇ ಎಂದು ಖಚಿತಪಡಿಸಿ; ತಟ್ಟೆಯಲ್ಲಿ ನೀರು ನಿಲ್ಲಲು ಬಿಡಬೇಡಿ.'
        : 'Container / raised bed: Confirm drainage holes stay clear and empty water saucers promptly so roots do not sit saturated.'
    );
  } else if (environment === 'greenhouse_indoor') {
    notes.push(
      isKn
        ? 'ಪಾಲಿಹೌಸ್ / ಒಳಾಂಗಣ: ಒಳಗಿನ ತೇವಾಂಶ ಹೆಚ್ಚಾದಾಗ ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ ಮತ್ತು ಬಾಧಿತ ಸಸಿಗಳನ್ನು ಆರೋಗ್ಯಕರ ಗಿಡಗಳಿಂದ ದೂರವಿಡಿ.'
        : 'Greenhouse / indoor setting: Increase air circulation during humid hours to dry leaf condensation quickly and isolate affected pots.'
    );
  }

  if (trimmedLoc) {
    notes.push(
      isKn
        ? `${trimmedLoc} ಪ್ರದೇಶದ ಹಂಗಾಮು, ಮಳೆ ಮತ್ತು ಸ್ಥಳೀಯ ಕೃಷಿ ನಿಯಮಗಳು ಬೆಳೆ ನಿರ್ವಹಣೆಯ ಮೇಲೆ ಪರಿಣಾಮ ಬೀರುತ್ತವೆ. ಇಲ್ಲಿನ ಮಾಹಿತಿಯು ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ ಮಾತ್ರ—ಪ್ರದೇಶ-ನಿರ್ದಿಷ್ಟ ಬಿತ್ತನೆ ಸಮಯ ಅಥವಾ ಔಷಧಿ ಸಲಹೆಗಾಗಿ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ / ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರವನ್ನು ಸಂಪರ್ಕಿಸಿ.`
        : `Growing conditions, pest pressure, and permitted treatments vary around ${trimmedLoc}. This guide provides general reference only—verify local planting windows and approved practices with your nearest agricultural extension office.`
    );
  }

  return notes;
}

export function buildCropGuideDetails({
  crop,
  location = '',
  environment = '',
  language = 'en',
}) {
  if (!crop) return null;
  const isKn = language === 'kn';
  const hasScannerClasses = Array.isArray(crop.plantVillageClasses) && crop.plantVillageClasses.length > 0;

  return {
    id: crop.id,
    name: crop.name,
    localizedName: getLocalizedCropName(crop.name, language),
    sources: CROP_GUIDE_DATA.sources,
    hasScannerClasses,
    scannerClassCount: crop.plantVillageClasses?.length || 0,
    scannerCoverageNote: hasScannerClasses
      ? isKn
        ? `ಸ್ಥಳೀಯ PlantVillage ಎಲೆ ಮಾದರಿಯು ಈ ಬೆಳೆಯ ${crop.plantVillageClasses.length} ಎಲೆ ವರ್ಗಗಳನ್ನು ಒಳಗೊಂಡಿದೆ (ಸಂಭಾವ್ಯ ದೃಶ್ಯ ಅಂದಾಜು ಮಾತ್ರ).`
        : `Included in the local PlantVillage leaf scanner (${crop.plantVillageClasses.length} leaf classes; screening estimates only).`
      : isKn
        ? 'ಈ ಬೆಳೆಯು ಸ್ಥಳೀಯ 14-ಬೆಳೆ PlantVillage ಎಲೆ ವರ್ಗಗಳ ಪಟ್ಟಿಯಲ್ಲಿ ನೇರವಾಗಿಲ್ಲ; ಸ್ಕ್ಯಾನರ್ ಸಾಮಾನ್ಯ ಎಲೆ ಲಕ್ಷಣಗಳನ್ನು ಮಾತ್ರ ಪರಿಶೀಲಿಸುತ್ತದೆ.'
        : 'Not directly included in the 14-crop PlantVillage scanner class list; leaf scans provide general visual screening only.',
    careTips: buildCareTipsFromCrop(crop, language),
    environmentalBaseline: CROP_GUIDE_DATA.soilSummary.Healthy,
    soilTotalRows: CROP_GUIDE_DATA.soilTotalRows,
    problems: crop.problems.map((p) => ({
      ...p,
      localizedCategory: localizeDiseaseCategory(p.diseaseCategory, language),
      localizedParts: localizePlantParts(p.affectedPlantPart, language),
    })),
    soilChecks: buildSoilChecksForCrop(crop, language),
    monitoring: buildMonitoringAndPhotoAdvice(crop, language),
    environmentNotes: buildLocationAndEnvironmentNotes({ location, environment, language }),
  };
}

export function evaluateSoilQuickCheck({
  moisture = '',
  ph = '',
  drainage = '',
  language = 'en',
}) {
  const isKn = language === 'kn';
  const healthy = CROP_GUIDE_DATA.soilSummary.Healthy;
  const highStress = CROP_GUIDE_DATA.soilSummary['High Stress'];
  const findings = [];

  const moistNum = moisture === '' ? null : Number(moisture);
  const phNum = ph === '' ? null : Number(ph);

  if (moistNum !== null && Number.isFinite(moistNum)) {
    if (moistNum < 20) {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ ತೇವಾಂಶ (${moistNum}%) ಕಡಿಮೆ ಇದೆ: Plant-Health ಡೇಟಾಸೆಟ್‌ನಲ್ಲಿ ಹೆಚ್ಚು ಒತ್ತಡದ (High Stress) ಸಸ್ಯಗಳು ಸರಾಸರಿ ${highStress.moisture.avg}% ತೇವಾಂಶ ಹೊಂದಿದ್ದವು (ಆರೋಗ್ಯಕರ ವ್ಯಾಪ್ತಿ ${healthy.moisture.min}–${healthy.moisture.max}%).`
          : `Moisture (${moistNum}%) is in a drier range: in ${CROP_GUIDE_DATA.sources.soilHealth}, High Stress rows averaged ${highStress.moisture.avg}% moisture compared with ${healthy.moisture.min}–${healthy.moisture.max}% in Healthy rows.`
      );
    } else if (moistNum >= healthy.moisture.min && moistNum <= healthy.moisture.max) {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ ತೇವಾಂಶ (${moistNum}%) ಡೇಟಾಸೆಟ್‌ನ ಆರೋಗ್ಯಕರ ವ್ಯಾಪ್ತಿ (${healthy.moisture.min}–${healthy.moisture.max}%) ಒಳಗಿದೆ.`
          : `Moisture (${moistNum}%) falls inside the Healthy sample range (${healthy.moisture.min}–${healthy.moisture.max}%) in ${CROP_GUIDE_DATA.sources.soilHealth}.`
      );
    } else if (moistNum > 45) {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ ತೇವಾಂಶ (${moistNum}%) ಹೆಚ್ಚಾಗಿರಬಹುದು: ನೀರು ನಿಲ್ಲುವಿಕೆಯಿಂದ ಬೇರು ಕೊಳೆಯುವ ಅಪಾಯ ತಪ್ಪಿಸಲು ಮಣ್ಣಿನ ಬಸಿದುಹೋಗುವಿಕೆ ಪರಿಶೀಲಿಸಿ.`
          : `Moisture (${moistNum}%) appears quite high—check pot or bed drainage so roots do not become waterlogged.`
      );
    } else {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ ತೇವಾಂಶ (${moistNum}%) ಮಧ್ಯಮ ಮಟ್ಟದಲ್ಲಿದೆ (ಆರೋಗ್ಯಕರ ಡೇಟಾಸೆಟ್ ಸರಾಸರಿ ${healthy.moisture.avg}%).`
          : `Moisture (${moistNum}%) is near the moderate dataset range (Healthy samples averaged ${healthy.moisture.avg}%).`
      );
    }
  }

  if (phNum !== null && Number.isFinite(phNum)) {
    if (phNum < 5.5 || phNum > 7.5) {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ pH (${phNum}) ಸಾಮಾನ್ಯ ಕೃಷಿ ವ್ಯಾಪ್ತಿ (${healthy.ph.min}–${healthy.ph.max}) ಕ್ಕಿಂತ ಹೊರಗಿದೆ; ನಿಖರ ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಲು ಸಲಹೆ ನೀಡಲಾಗುತ್ತದೆ.`
          : `Soil pH (${phNum}) is outside the ${healthy.ph.min}–${healthy.ph.max} range observed across the 1,200 plant-health dataset samples; confirm with a lab soil test before amending.`
      );
    } else {
      findings.push(
        isKn
          ? `ಮಣ್ಣಿನ pH (${phNum}) ಡೇಟಾಸೆಟ್‌ನ ಗಮನಿಸಿದ ವ್ಯಾಪ್ತಿ (${healthy.ph.min}–${healthy.ph.max}) ಒಳಗಿದೆ.`
          : `Soil pH (${phNum}) is within the general ${healthy.ph.min}–${healthy.ph.max} range observed in the plant-health dataset.`
      );
    }
  }

  if (drainage === 'soggy') {
    findings.push(
      isKn
        ? 'ನೀರು ನಿಲ್ಲುವ / ಒದ್ದೆ ಮಣ್ಣು: ಮುಂದಿನ ನೀರು ಹಾಕುವ ಮೊದಲು ಮೇಲ್ಮೈ 1 ಇಂಚು ಮಣ್ಣು ಒಣಗಲು ಬಿಡಿ ಮತ್ತು ಕುಂಡ/ಮಡಿ ಬಸಿಗಾಲುವೆ ರಂಧ್ರಗಳನ್ನು ತೆರೆಯಿರಿ.'
        : 'Soggy / standing moisture: Let the top 1 inch of soil dry before watering again and clear pot or bed drainage outlets.'
    );
  } else if (drainage === 'dry') {
    findings.push(
      isKn
        ? 'ಒಣ / ಗಟ್ಟಿಯಾದ ಮಣ್ಣು: ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಗಿಡದ ಬುಡಕ್ಕೆ ನಿಧಾನವಾಗಿ ನೀರು ಹಾಕಿ ಮತ್ತು ತೇವಾಂಶ ಉಳಿಸಲು ಒಣ ಮಲ್ಚ್ ಬಳಸಿ.'
        : 'Dry / crusted surface: Water deeply at the soil line in the morning and add organic mulch to slow evaporation.'
    );
  } else if (drainage === 'moist') {
    findings.push(
      isKn
        ? 'ಸಮತೋಲಿತ ತೇವಾಂಶ: ಹಿತವಾದ ತೇವಾಂಶವಿರುವುದು ಬೇರಿನ ಆರೋಗ್ಯಕ್ಕೆ ಒಳ್ಳೆಯದು; ನಿಯಮಿತವಾಗಿ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ.'
        : 'Balanced moist soil: Even, well-drained moisture supports steady root uptake—continue routine leaf checks.'
    );
  }

  return findings;
}
