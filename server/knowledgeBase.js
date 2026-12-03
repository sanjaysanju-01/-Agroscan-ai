import fs from 'node:fs';
import path from 'node:path';

/**
 * Parses CSV text handling quoted fields, escaped quotes, and CRLF/LF newlines.
 * @param {string} csvText
 * @returns {Array<Record<string, string>>}
 */
export function parseCsvRecords(csvText) {
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;

  const text = String(csvText || '').replace(/^\uFEFF/, '');
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    const next = text[i + 1];

    if (inQuotes) {
      if (ch === '"' && next === '"') {
        field += '"';
        i += 1;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        field += ch;
      }
      continue;
    }

    if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(field.trim());
      field = '';
    } else if (ch === '\r' && next === '\n') {
      row.push(field.trim());
      rows.push(row);
      row = [];
      field = '';
      i += 1;
    } else if (ch === '\n' || ch === '\r') {
      row.push(field.trim());
      rows.push(row);
      row = [];
      field = '';
    } else {
      field += ch;
    }
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field.trim());
    rows.push(row);
  }

  if (rows.length < 2) return [];
  const headers = rows[0];
  const records = [];

  for (let r = 1; r < rows.length; r += 1) {
    const values = rows[r];
    if (values.length === 1 && values[0] === '') continue;
    const obj = {};
    for (let c = 0; c < headers.length; c += 1) {
      obj[headers[c]] = values[c] ?? '';
    }
    records.push(obj);
  }

  return records;
}

function normalizeToken(value) {
  return String(value || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

function tokenize(value) {
  return normalizeToken(value)
    .split(/\s+/)
    .filter((t) => t.length >= 3 && !['the', 'and', 'for', 'with', 'possible', 'leaf'].includes(t));
}

/**
 * Loads the downloaded Kaggle plant disease datasets from data/kaggle/raw into an indexed knowledge base.
 */
export function loadKaggleKnowledgeBase({
  rawDir = path.resolve(process.cwd(), 'data', 'kaggle', 'raw'),
} = {}) {
  const globalDir = path.join(
    rawDir,
    'abdulmaliklodhra__global-crop-disease-risk-prediction-and-solution'
  );
  const botDir = path.join(rawDir, 'aliaskarakimbekov__plant-disease-bot-files');

  const symptomsCsvPath = path.join(globalDir, 'disease_knowledge_base_symptoms_controls.csv');
  const solutionCsvPath = path.join(globalDir, 'crop_disease_solution_library.csv');
  const countrySummaryCsvPath = path.join(globalDir, 'country_crop_disease_summary.csv');
  const classMappingPath = path.join(botDir, 'class_mapping.json');

  const recordsByKey = new Map();

  if (fs.existsSync(symptomsCsvPath)) {
    const symptomRows = parseCsvRecords(fs.readFileSync(symptomsCsvPath, 'utf8'));
    for (const row of symptomRows) {
      const key = `${normalizeToken(row.crop_type)}::${normalizeToken(row.disease_name)}`;
      recordsByKey.set(key, {
        cropType: row.crop_type,
        diseaseName: row.disease_name,
        diseaseCategory: row.disease_category,
        symptoms: row.symptoms,
        affectedPlantPart: row.affected_plant_part,
        biologicalControl: row.biological_control,
        chemicalControl: row.chemical_control,
        preventionMethod: row.prevention_method,
        baseSeverityIndex: Number(row.base_severity_index) || null,
        actionPriority: '',
        advisoryNote: '',
      });
    }
  }

  if (fs.existsSync(solutionCsvPath)) {
    const solutionRows = parseCsvRecords(fs.readFileSync(solutionCsvPath, 'utf8'));
    for (const row of solutionRows) {
      const key = `${normalizeToken(row.crop_type)}::${normalizeToken(row.disease_name)}`;
      const existing = recordsByKey.get(key) || {
        cropType: row.crop_type,
        diseaseName: row.disease_name,
        diseaseCategory: row.disease_category,
        symptoms: row.symptoms,
        affectedPlantPart: row.affected_plant_part,
        biologicalControl: row.biological_control,
        chemicalControl: row.chemical_control,
        preventionMethod: row.prevention_method,
        baseSeverityIndex: null,
      };
      existing.actionPriority = row.recommended_action_priority || '';
      existing.advisoryNote = row.farmer_advisory_note || '';
      recordsByKey.set(key, existing);
    }
  }

  let plantVillageClasses = [];
  if (fs.existsSync(classMappingPath)) {
    try {
      const parsed = JSON.parse(fs.readFileSync(classMappingPath, 'utf8'));
      if (Array.isArray(parsed)) {
        plantVillageClasses = parsed.filter((c) => typeof c === 'string');
      }
    } catch {
      plantVillageClasses = [];
    }
  }

  let countryRecordsCount = 0;
  if (fs.existsSync(countrySummaryCsvPath)) {
    const summaryRows = parseCsvRecords(fs.readFileSync(countrySummaryCsvPath, 'utf8'));
    countryRecordsCount = summaryRows.length;
  }

  const diseaseRecords = Array.from(recordsByKey.values());
  const crops = Array.from(new Set(diseaseRecords.map((r) => r.cropType).filter(Boolean))).sort();

  return {
    loaded: diseaseRecords.length > 0 || plantVillageClasses.length > 0,
    diseaseRecords,
    plantVillageClasses,
    crops,
    stats: {
      diseaseRecordCount: diseaseRecords.length,
      cropCount: crops.length,
      plantVillageClassCount: plantVillageClasses.length,
      countrySummaryRows: countryRecordsCount,
    },
    datasetSources: [
      'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution',
      'aliaskarakimbekov/plant-disease-bot-files (PlantVillage 39 classes)',
      'ziya07/plant-health-data',
    ],
  };
}

/**
 * Searches the Kaggle knowledge base by crop, disease, or symptom query.
 */
export function searchKnowledgeBase(kb, query = '', limit = 12) {
  if (!kb?.loaded) return [];
  const q = normalizeToken(query);
  if (!q) return kb.diseaseRecords.slice(0, limit);

  const tokens = tokenize(q);
  const scored = kb.diseaseRecords
    .map((record) => {
      const haystack = normalizeToken(
        `${record.cropType} ${record.diseaseName} ${record.diseaseCategory} ${record.symptoms} ${record.biologicalControl} ${record.preventionMethod}`
      );
      let score = 0;
      if (haystack.includes(q)) score += 5;
      for (const tok of tokens) {
        if (haystack.includes(tok)) score += 2;
      }
      return { record, score };
    })
    .filter((entry) => entry.score > 0)
    .sort((a, b) => b.score - a.score);

  return scored.slice(0, limit).map((s) => s.record);
}

/**
 * Builds concise Kaggle dataset grounding context to inject into the vision AI prompt.
 */
export function buildPromptReferenceContext(kb, { plantType = '' } = {}) {
  if (!kb?.loaded) return '';

  const matchingRecords = plantType.trim()
    ? searchKnowledgeBase(kb, plantType, 12)
    : kb.diseaseRecords.slice(0, 18);

  const recordLines = matchingRecords.map(
    (r) =>
      `- ${r.cropType} | ${r.diseaseName} (${r.diseaseCategory}): Symptoms=[${r.symptoms}]; Low-risk/bio=[${r.biologicalControl}]; Chemical category=[${r.chemicalControl}]; Prevention=[${r.preventionMethod}]`
  );

  const pvLine =
    kb.plantVillageClasses.length > 0
      ? `PlantVillage canonical leaf classes (${kb.plantVillageClasses.length}): ${kb.plantVillageClasses
          .filter((c) => c !== 'Background_without_leaves')
          .join(', ')}`
      : '';

  return [
    'REFERENCE TAXONOMY FROM SYNCED KAGGLE PLANT DISEASE DATASETS (use to standardize naming and double-check symptoms, without forcing a match if the image looks different or unclear):',
    pvLine,
    recordLines.length > 0 ? 'Disease & control reference entries:\n' + recordLines.join('\n') : '',
  ]
    .filter(Boolean)
    .join('\n\n');
}

/**
 * Matches a normalized AI screening output against the Kaggle knowledge base
 * and attaches verified dataset reference details.
 */
export function enrichAnalysisWithKnowledgeBase(analysis, kb) {
  if (!kb?.loaded || !analysis || analysis.isClearImage === false) {
    return analysis;
  }

  const plantTokens = tokenize(analysis.plantName);
  const diseaseTokens = tokenize(analysis.possibleDisease);
  const allTokens = [...plantTokens, ...diseaseTokens];

  let bestRecord = null;
  let bestScore = 0;

  for (const record of kb.diseaseRecords) {
    const cropNorm = normalizeToken(record.cropType);
    const diseaseNorm = normalizeToken(record.diseaseName);
    let score = 0;

    for (const tok of plantTokens) {
      if (cropNorm.includes(tok)) score += 3;
    }
    for (const tok of diseaseTokens) {
      if (diseaseNorm.includes(tok)) score += 4;
    }
    for (const tok of allTokens) {
      if (normalizeToken(record.symptoms).includes(tok)) score += 1;
    }

    if (score > bestScore) {
      bestScore = score;
      bestRecord = record;
    }
  }

  const matchedPvClasses = kb.plantVillageClasses
    .filter((cls) => {
      const clsNorm = normalizeToken(cls);
      return diseaseTokens.some((tok) => clsNorm.includes(tok)) &&
        (plantTokens.length === 0 || plantTokens.some((tok) => clsNorm.includes(tok)));
    })
    .slice(0, 3);

  if (!bestRecord || bestScore < 4) {
    return {
      ...analysis,
      kaggleGrounding: {
        matched: false,
        datasetCount: kb.datasetSources.length,
        plantVillageClassesMatched: matchedPvClasses,
      },
    };
  }

  return {
    ...analysis,
    kaggleGrounding: {
      matched: true,
      sourceDataset: 'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution',
      cropType: bestRecord.cropType,
      diseaseName: bestRecord.diseaseName,
      diseaseCategory: bestRecord.diseaseCategory,
      affectedPlantPart: bestRecord.affectedPlantPart,
      referenceSymptoms: bestRecord.symptoms,
      biologicalControl: bestRecord.biologicalControl,
      chemicalControlCategory: bestRecord.chemicalControl,
      preventionMethod: bestRecord.preventionMethod,
      advisoryNote: bestRecord.advisoryNote,
      plantVillageClassesMatched: matchedPvClasses,
    },
  };
}
