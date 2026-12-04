export const FIELD_TRACKER_DB_NAME = 'agroscan_field_tracker_db';
export const FIELD_TRACKER_DB_VERSION = 1;
export const FIELD_TRACKER_STORE_NAME = 'fields';
export const FIELD_TRACKER_FALLBACK_KEY = 'agroscan_field_tracker_v1';
export const MAX_TRACKED_FIELDS = 30;

function generateRecordId(prefix = 'field') {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export function createFieldRecord({
  id,
  name = '',
  crop = '',
  plantingDate = '',
  location = '',
  now,
} = {}) {
  const cleanName = String(name || '').trim();
  const cleanCrop = String(crop || '').trim();
  const cleanDate = String(plantingDate || '').trim();
  const cleanLocation = String(location || '').trim();

  if (!cleanName || !cleanCrop || !cleanDate) {
    throw new Error('Field name, crop name, and planting date are required.');
  }

  const timestamp = now || new Date().toISOString();

  return {
    id: id || generateRecordId('field'),
    name: cleanName,
    crop: cleanCrop,
    plantingDate: cleanDate,
    location: cleanLocation,
    createdAt: timestamp,
    updatedAt: timestamp,
    records: [],
    observations: [],
  };
}

export function attachCheckRecordToField(
  fields,
  {
    fieldId,
    entryType = 'plant_scan',
    payload = {},
    thumbnailDataUrl = '',
    recordedAt,
  } = {}
) {
  if (!Array.isArray(fields) || !fieldId) return fields;
  const timestamp = recordedAt || new Date().toISOString();

  const normalizedRecord =
    entryType === 'soil_check'
      ? {
          id: generateRecordId('soil'),
          entryType: 'soil_check',
          recordedAt: timestamp,
          title: payload.crop ? `${payload.crop} — Soil check` : 'Soil check',
          summary: String(payload.summary || '').trim(),
          needsLabTestNotice: Boolean(payload.needsLabTestNotice),
          concerns: Array.isArray(payload.concerns) ? [...payload.concerns] : [],
          parameters: Array.isArray(payload.parameters)
            ? payload.parameters.map((p) => ({
                id: p.id,
                label: p.label,
                valueText: p.valueText,
                sourceTag: p.sourceTag,
                status: p.status,
              }))
            : [],
          thumbnailDataUrl: '',
        }
      : {
          id: generateRecordId('scan'),
          entryType: 'plant_scan',
          recordedAt: timestamp,
          fileName: String(payload.analyzedFileName || payload.fileName || 'leaf-scan.jpg'),
          plantName: String(payload.plantName || '').trim(),
          possibleDisease: String(payload.possibleDisease || '').trim(),
          confidence:
            payload.confidence !== null && payload.confidence !== undefined
              ? Number(payload.confidence)
              : null,
          statusTone: payload.statusTone || 'warning',
          isClearImage: payload.isClearImage !== false,
          isUncertainResult: Boolean(payload.isUncertainResult),
          summary: String(payload.summary || '').trim(),
          thumbnailDataUrl: thumbnailDataUrl || '',
        };

  return fields.map((field) => {
    if (field.id !== fieldId) return field;
    return {
      ...field,
      updatedAt: timestamp,
      records: [normalizedRecord, ...(Array.isArray(field.records) ? field.records : [])].slice(
        0,
        40
      ),
    };
  });
}

export function appendObservationToField(
  fields,
  {
    fieldId,
    firstAppeared = '',
    spreadStatus = 'localized',
    note = '',
    recordedAt,
  } = {}
) {
  if (!Array.isArray(fields) || !fieldId) return fields;
  const cleanNote = String(note || '').trim();
  const cleanFirst = String(firstAppeared || '').trim();
  if (!cleanNote && !cleanFirst) return fields;

  const allowedSpread = new Set(['none_seen', 'localized', 'spreading', 'stable']);
  const safeSpread = allowedSpread.has(spreadStatus) ? spreadStatus : 'localized';
  const timestamp = recordedAt || new Date().toISOString();

  const obs = {
    id: generateRecordId('obs'),
    recordedAt: timestamp,
    firstAppeared: cleanFirst,
    spreadStatus: safeSpread,
    note: cleanNote,
  };

  return fields.map((field) => {
    if (field.id !== fieldId) return field;
    return {
      ...field,
      updatedAt: timestamp,
      observations: [obs, ...(Array.isArray(field.observations) ? field.observations : [])].slice(
        0,
        50
      ),
    };
  });
}

function daysBetween(isoOrDateA, nowDate) {
  if (!isoOrDateA) return null;
  const parsed = new Date(isoOrDateA);
  if (Number.isNaN(parsed.getTime())) return null;
  const diffMs = nowDate.getTime() - parsed.getTime();
  return Math.max(0, Math.floor(diffMs / (1000 * 60 * 60 * 24)));
}

export function buildFieldMonitoringReminders(
  field,
  { now = new Date(), language = 'en' } = {}
) {
  const isKn = language === 'kn';
  if (!field) return { cropAgeDays: null, reminders: [], disclaimer: '' };

  const current = now instanceof Date ? now : new Date(now);
  const cropAgeDays = daysBetween(field.plantingDate, current);
  const records = Array.isArray(field.records) ? field.records : [];
  const observations = Array.isArray(field.observations) ? field.observations : [];

  const latestPlantScan = records.find((r) => r.entryType === 'plant_scan') || null;
  const latestSoilCheck = records.find((r) => r.entryType === 'soil_check') || null;
  const latestObs = observations[0] || null;

  const daysSinceScan = latestPlantScan ? daysBetween(latestPlantScan.recordedAt, current) : null;
  const daysSinceObs = latestObs ? daysBetween(latestObs.recordedAt, current) : null;

  const reminders = [];

  if (latestObs?.spreadStatus === 'spreading') {
    reminders.push({
      id: 'spreading-followup',
      tone: 'attention',
      text: isKn
        ? `ನೀವು "${field.name}" ಜಮೀನಿನಲ್ಲಿ ಲಕ್ಷಣಗಳು ಹರಡುತ್ತಿವೆ ಎಂದು ಗುರುತಿಸಿದ್ದೀರಿ. ಹೊಸ ಎಲೆಗಳ ಮೇಲ್ಭಾಗ ಮತ್ತು ಕೆಳಭಾಗವನ್ನು ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ ಬದಲಾವಣೆಯನ್ನು ದಾಖಲಿಸಿ.`
        : `You noted symptoms are spreading in "${field.name}". Re-check newer leaves and nearby plants in person soon and record fresh notes.`,
    });
  }

  if (!latestPlantScan) {
    reminders.push({
      id: 'first-scan',
      tone: 'routine',
      text: isKn
        ? `${field.crop} ಬೆಳೆಗೆ ಇನ್ನೂ ಯಾವುದೇ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಉಳಿಸಲಾಗಿಲ್ಲ. ಆರಂಭಿಕ ಎಲೆಯ ಸ್ಥಿತಿಯನ್ನು ದಾಖಲಿಸಲು ಹಗಲು ಬೆಳಕಿನಲ್ಲಿ ಎಲೆ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ.`
        : `No plant scan saved for ${field.crop} yet. Take a baseline daylight leaf photo during your next field walk.`,
    });
  } else if (daysSinceScan !== null && daysSinceScan >= 7) {
    reminders.push({
      id: 'scan-refresh',
      tone: 'routine',
      text: isKn
        ? `ಕೊನೆಯ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ ${daysSinceScan} ದಿನಗಳಾಗಿವೆ. ಕೆಳಗಿನ ಎಲೆಗಳು ಮತ್ತು ಹೊಸ ಕುಡಿಗಳನ್ನು ಗಮನಿಸಿ.`
        : `It has been ${daysSinceScan} days since your last saved leaf scan here. Check lower leaves and new shoots for changes.`,
    });
  } else if (latestPlantScan.statusTone !== 'healthy') {
    reminders.push({
      id: 'watch-caution',
      tone: 'attention',
      text: isKn
        ? `ಇತ್ತೀಚಿನ ಎಲೆ ಸ್ಕ್ಯಾನ್ ಸಂಭಾವ್ಯ ಎಚ್ಚರಿಕೆ ತೋರಿಸಿದೆ. ಕೆಲವು ದಿನಗಳಲ್ಲಿ ಅದೇ ಸಸ್ಯಗಳನ್ನು ಮತ್ತೆ ಪರಿಶೀಲಿಸಿ.`
        : `Your latest saved scan flagged a possible issue. Inspect the same plants again in a few days to note whether spots stay stable.`,
    });
  }

  if (!latestSoilCheck) {
    reminders.push({
      id: 'soil-baseline',
      tone: 'routine',
      text: isKn
        ? `${field.crop} ಜಮೀನಿಗೆ ಇನ್ನೂ ಮಣ್ಣು ಪರೀಕ್ಷಾ ದಾಖಲೆ ಇಲ್ಲ. ತೇವಾಂಶ, pH ಅಥವಾ ಮಣ್ಣು ಪರೀಕ್ಷಾ ಕಾರ್ಡ್ ಮೌಲ್ಯಗಳು ಇದ್ದರೆ ಉಳಿಸಿ.`
        : `No soil check is linked yet. If you measure soil pH, moisture, or lab NPK values, save them here.`,
    });
  }

  if (!latestObs || (daysSinceObs !== null && daysSinceObs >= 7)) {
    reminders.push({
      id: 'observation-check',
      tone: 'routine',
      text: isKn
        ? 'ವಾರಕ್ಕೆ ಒಮ್ಮೆ ಬೆಳೆ, ಮಣ್ಣಿನ ತೇವಾಂಶ ಮತ್ತು ಕೀಟಗಳ ಕುರಿತು ಸರಳ ಟಿಪ್ಪಣಿ ಬರೆಯಿರಿ.'
        : 'Record a brief field note weekly on foliage condition, soil moisture, and insect activity.',
    });
  }

  const disclaimer = isKn
    ? 'ನಿಗಾ ಜ್ಞಾಪನೆ ಸೂಚನೆ: ಈ ಜ್ಞಾಪನೆಗಳು ಎಲೆ ಮತ್ತು ಮಣ್ಣನ್ನು ಗಮನಿಸಲು ಮಾತ್ರ — ಇವು ರೋಗ ಚಿಕಿತ್ಸೆ, ಔಷಧಿ ಪ್ರಮಾಣ ಅಥವಾ ಸಿಂಪಡಣೆ ವೇಳಾಪಟ್ಟಿಯಲ್ಲ.'
    : 'Monitoring notice: These reminders only schedule visual checks and notes—they are not disease treatments, chemical doses, or spray schedules.';

  return {
    cropAgeDays,
    reminders,
    disclaimer,
  };
}

function readFallbackFields(storageObj) {
  try {
    const ls =
      storageObj || (typeof window !== 'undefined' && window.localStorage ? window.localStorage : null);
    if (!ls) return [];
    const raw = ls.getItem(FIELD_TRACKER_FALLBACK_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeFallbackFields(fields, storageObj) {
  try {
    const ls =
      storageObj || (typeof window !== 'undefined' && window.localStorage ? window.localStorage : null);
    if (!ls) return;
    ls.setItem(FIELD_TRACKER_FALLBACK_KEY, JSON.stringify(fields.slice(0, MAX_TRACKED_FIELDS)));
  } catch {
    // Ignore storage quota errors
  }
}

function openFieldsDb() {
  return new Promise((resolve, reject) => {
    if (typeof window === 'undefined' || !window.indexedDB) {
      reject(new Error('IndexedDB unavailable'));
      return;
    }
    const req = window.indexedDB.open(FIELD_TRACKER_DB_NAME, FIELD_TRACKER_DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(FIELD_TRACKER_STORE_NAME)) {
        db.createObjectStore(FIELD_TRACKER_STORE_NAME, { keyPath: 'id' });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error || new Error('Failed to open field tracker DB'));
  });
}

export async function loadTrackedFields(storageOverride = null) {
  if (storageOverride) {
    return readFallbackFields(storageOverride).sort((a, b) =>
      String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''))
    );
  }

  try {
    const db = await openFieldsDb();
    const items = await new Promise((resolve, reject) => {
      const tx = db.transaction(FIELD_TRACKER_STORE_NAME, 'readonly');
      const req = tx.objectStore(FIELD_TRACKER_STORE_NAME).getAll();
      req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : []);
      req.onerror = () => reject(req.error);
    });
    db.close();
    const merged = items.length > 0 ? items : readFallbackFields();
    return merged.sort((a, b) => String(b.updatedAt || '').localeCompare(String(a.updatedAt || '')));
  } catch {
    return readFallbackFields().sort((a, b) =>
      String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''))
    );
  }
}

export async function persistTrackedFields(fields, storageOverride = null) {
  const trimmed = Array.isArray(fields) ? fields.slice(0, MAX_TRACKED_FIELDS) : [];
  if (storageOverride) {
    writeFallbackFields(trimmed, storageOverride);
    return trimmed;
  }

  writeFallbackFields(trimmed);
  try {
    const db = await openFieldsDb();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(FIELD_TRACKER_STORE_NAME, 'readwrite');
      const store = tx.objectStore(FIELD_TRACKER_STORE_NAME);
      store.clear();
      for (const item of trimmed) {
        store.put(item);
      }
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    });
    db.close();
  } catch {
    // Fallback already persisted
  }

  return trimmed;
}
