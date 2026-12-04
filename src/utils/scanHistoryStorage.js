import { blobToDataUrl } from './apiClient.js';

export const SCAN_HISTORY_DB_NAME = 'plantcare_ai_db';
export const SCAN_HISTORY_DB_VERSION = 1;
export const SCAN_HISTORY_STORE_NAME = 'scan_history';
export const SCAN_HISTORY_FALLBACK_KEY = 'plantcare_scan_history_v1';
export const MAX_HISTORY_ITEMS = 50;

const UNIDENTIFIED_PLANT_PATTERNS = [
  /^unknown(\s+plant)?$/i,
  /^unidentified(\s+plant)?$/i,
  /^not\s+identified$/i,
  /^n\/a$/i,
  /^none$/i,
];

export function isPlantNameIdentified(plantName) {
  if (typeof plantName !== 'string') return false;
  const trimmed = plantName.trim();
  if (!trimmed) return false;
  return !UNIDENTIFIED_PLANT_PATTERNS.some((pattern) => pattern.test(trimmed));
}

function generateScanId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `scan-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

export function createScanHistoryEntry({
  id,
  analysisResult,
  selectedImage = null,
  photoDataUrl = '',
  thumbnailDataUrl = '',
  plantIdentifier = '',
  fieldId = '',
  fieldName = '',
  language = 'en',
  scannedAt,
} = {}) {
  const analysis = analysisResult ? structuredClone(analysisResult) : {};
  const rawPlantName = typeof analysis.plantName === 'string' ? analysis.plantName.trim() : '';
  const plantName = isPlantNameIdentified(rawPlantName) ? rawPlantName : '';
  const cleanPlantIdentifier =
    String(plantIdentifier || fieldName || plantName || '').trim();
  const stressFingerprint = analysis.stressFingerprint || null;
  const rawConfidence = Number(analysis.confidence);
  const confidence = Number.isFinite(rawConfidence)
    ? Math.max(0, Math.min(100, Math.round(rawConfidence)))
    : null;

  const fallbackPhoto = photoDataUrl || selectedImage?.previewUrl || '';
  const resolvedThumb = thumbnailDataUrl || fallbackPhoto;

  return {
    id: id || generateScanId(),
    scannedAt: scannedAt || new Date().toISOString(),
    language: language === 'kn' ? 'kn' : 'en',
    source: selectedImage?.source || analysis.inputKind || 'upload',
    fileName: analysis.analyzedFileName || selectedImage?.fileName || 'plant-leaf.jpg',
    plantName,
    plantIdentifier: cleanPlantIdentifier,
    fieldId: String(fieldId || '').trim(),
    fieldName: String(fieldName || '').trim(),
    featureVersion: stressFingerprint?.featureVersion || null,
    stressFingerprint,
    possibleDisease: typeof analysis.possibleDisease === 'string' ? analysis.possibleDisease.trim() : '',
    confidence,
    confidenceLabel:
      typeof analysis.confidenceLabel === 'string' ? analysis.confidenceLabel.trim() : '',
    statusTone: analysis.statusTone || 'warning',
    severity: typeof analysis.severity === 'string' ? analysis.severity.trim() : '',
    summary: typeof analysis.summary === 'string' ? analysis.summary.trim() : '',
    isDemo: Boolean(analysis.isDemo),
    photoDataUrl: fallbackPhoto,
    thumbnailDataUrl: resolvedThumb,
    analysis,
  };
}

function resizeDataUrl(dataUrl, maxDimension, quality = 0.84) {
  return new Promise((resolve) => {
    if (
      typeof document === 'undefined' ||
      typeof Image === 'undefined' ||
      !dataUrl ||
      !dataUrl.startsWith('data:image/')
    ) {
      resolve(dataUrl || '');
      return;
    }

    const img = new Image();
    img.onload = () => {
      try {
        const { width, height } = img;
        if (!width || !height) {
          resolve(dataUrl);
          return;
        }

        const scale = Math.min(1, maxDimension / Math.max(width, height));
        const targetWidth = Math.max(1, Math.round(width * scale));
        const targetHeight = Math.max(1, Math.round(height * scale));

        if (scale === 1 && dataUrl.length < 350_000) {
          resolve(dataUrl);
          return;
        }

        const canvas = document.createElement('canvas');
        canvas.width = targetWidth;
        canvas.height = targetHeight;
        const ctx = canvas.getContext('2d');
        if (!ctx) {
          resolve(dataUrl);
          return;
        }

        ctx.drawImage(img, 0, 0, targetWidth, targetHeight);
        resolve(canvas.toDataURL('image/jpeg', quality));
      } catch {
        resolve(dataUrl);
      }
    };
    img.onerror = () => resolve(dataUrl);
    img.src = dataUrl;
  });
}

/**
 * Converts the selected upload/capture/sample leaf image into persistent on-device data URLs.
 * Nothing is uploaded to any server for history persistence.
 */
export async function prepareScanPhotoForStorage(selectedImage) {
  if (!selectedImage) {
    return { photoDataUrl: '', thumbnailDataUrl: '' };
  }

  try {
    let rawBlob = selectedImage.file || selectedImage.blob || null;

    if (!rawBlob && selectedImage.previewUrl) {
      if (selectedImage.previewUrl.startsWith('data:')) {
        const photoDataUrl = await resizeDataUrl(selectedImage.previewUrl, 1280, 0.86);
        const thumbnailDataUrl = await resizeDataUrl(photoDataUrl, 420, 0.8);
        return { photoDataUrl, thumbnailDataUrl };
      }

      if (typeof fetch === 'function') {
        const response = await fetch(selectedImage.previewUrl);
        if (response.ok) {
          rawBlob = await response.blob();
        }
      }
    }

    if (rawBlob) {
      const originalDataUrl = await blobToDataUrl(rawBlob);
      const photoDataUrl = await resizeDataUrl(originalDataUrl, 1280, 0.86);
      const thumbnailDataUrl = await resizeDataUrl(photoDataUrl, 420, 0.8);
      return { photoDataUrl, thumbnailDataUrl };
    }
  } catch {
    // Fall back to existing preview URL if non-blob, or empty string
  }

  const fallback =
    selectedImage.previewUrl && !selectedImage.previewUrl.startsWith('blob:')
      ? selectedImage.previewUrl
      : '';
  return { photoDataUrl: fallback, thumbnailDataUrl: fallback };
}

function sortHistoryNewestFirst(items) {
  return [...items].sort((a, b) => {
    const timeA = Date.parse(a?.scannedAt || '') || 0;
    const timeB = Date.parse(b?.scannedAt || '') || 0;
    return timeB - timeA;
  });
}

function openHistoryDatabase(idbFactory = typeof window !== 'undefined' ? window.indexedDB : null) {
  return new Promise((resolve, reject) => {
    if (!idbFactory || typeof idbFactory.open !== 'function') {
      reject(new Error('IndexedDB is unavailable'));
      return;
    }

    const request = idbFactory.open(SCAN_HISTORY_DB_NAME, SCAN_HISTORY_DB_VERSION);

    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(SCAN_HISTORY_STORE_NAME)) {
        const store = db.createObjectStore(SCAN_HISTORY_STORE_NAME, { keyPath: 'id' });
        store.createIndex('scannedAt', 'scannedAt', { unique: false });
      }
    };

    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error || new Error('Failed to open IndexedDB'));
  });
}

function readAllFromIndexedDb(idbFactory) {
  return openHistoryDatabase(idbFactory).then(
    (db) =>
      new Promise((resolve, reject) => {
        const tx = db.transaction(SCAN_HISTORY_STORE_NAME, 'readonly');
        const store = tx.objectStore(SCAN_HISTORY_STORE_NAME);
        const request = store.getAll();
        request.onsuccess = () => resolve(sortHistoryNewestFirst(request.result || []));
        request.onerror = () => reject(request.error || new Error('Failed to read scan history'));
        tx.oncomplete = () => db.close();
      })
  );
}

async function trimOverflowIndexedDb(db, maxItems) {
  return new Promise((resolve) => {
    const tx = db.transaction(SCAN_HISTORY_STORE_NAME, 'readwrite');
    const store = tx.objectStore(SCAN_HISTORY_STORE_NAME);
    const req = store.getAll();
    req.onsuccess = () => {
      const sorted = sortHistoryNewestFirst(req.result || []);
      const toRemove = sorted.slice(maxItems);
      for (const oldItem of toRemove) {
        store.delete(oldItem.id);
      }
    };
    tx.oncomplete = () => resolve();
    tx.onerror = () => resolve();
  });
}

function putInIndexedDb(entry, idbFactory) {
  return openHistoryDatabase(idbFactory).then(
    (db) =>
      new Promise((resolve, reject) => {
        const tx = db.transaction(SCAN_HISTORY_STORE_NAME, 'readwrite');
        const store = tx.objectStore(SCAN_HISTORY_STORE_NAME);
        store.put(entry);
        tx.oncomplete = async () => {
          await trimOverflowIndexedDb(db, MAX_HISTORY_ITEMS);
          db.close();
          resolve(entry);
        };
        tx.onerror = () => {
          db.close();
          reject(tx.error || new Error('Failed to save scan history entry'));
        };
      })
  );
}

function deleteFromIndexedDb(id, idbFactory) {
  return openHistoryDatabase(idbFactory).then(
    (db) =>
      new Promise((resolve, reject) => {
        const tx = db.transaction(SCAN_HISTORY_STORE_NAME, 'readwrite');
        const store = tx.objectStore(SCAN_HISTORY_STORE_NAME);
        store.delete(id);
        tx.oncomplete = () => {
          db.close();
          resolve();
        };
        tx.onerror = () => {
          db.close();
          reject(tx.error || new Error('Failed to delete scan history entry'));
        };
      })
  );
}

function clearIndexedDb(idbFactory) {
  return openHistoryDatabase(idbFactory).then(
    (db) =>
      new Promise((resolve, reject) => {
        const tx = db.transaction(SCAN_HISTORY_STORE_NAME, 'readwrite');
        const store = tx.objectStore(SCAN_HISTORY_STORE_NAME);
        store.clear();
        tx.oncomplete = () => {
          db.close();
          resolve();
        };
        tx.onerror = () => {
          db.close();
          reject(tx.error || new Error('Failed to clear scan history'));
        };
      })
  );
}

function readFallbackStorage(storage = typeof window !== 'undefined' ? window.localStorage : null) {
  try {
    const raw = storage?.getItem(SCAN_HISTORY_FALLBACK_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? sortHistoryNewestFirst(parsed) : [];
  } catch {
    return [];
  }
}

function writeFallbackStorage(
  items,
  storage = typeof window !== 'undefined' ? window.localStorage : null
) {
  if (!storage) return false;

  const trimmed = sortHistoryNewestFirst(items).slice(0, MAX_HISTORY_ITEMS);

  try {
    storage.setItem(SCAN_HISTORY_FALLBACK_KEY, JSON.stringify(trimmed));
    return true;
  } catch {
    // If localStorage hits quota, retry keeping only compact thumbnails on older entries
    try {
      const compact = trimmed.slice(0, 12).map((item, idx) =>
        idx === 0
          ? item
          : {
              ...item,
              photoDataUrl: item.thumbnailDataUrl || item.photoDataUrl,
            }
      );
      storage.setItem(SCAN_HISTORY_FALLBACK_KEY, JSON.stringify(compact));
      return true;
    } catch {
      return false;
    }
  }
}

export async function loadScanHistory({
  indexedDB = typeof window !== 'undefined' ? window.indexedDB : null,
  localStorage = typeof window !== 'undefined' ? window.localStorage : null,
} = {}) {
  if (indexedDB) {
    try {
      return await readAllFromIndexedDb(indexedDB);
    } catch {
      // Fall back to localStorage below
    }
  }
  return readFallbackStorage(localStorage);
}

export async function saveScanHistoryItem(
  entry,
  {
    indexedDB = typeof window !== 'undefined' ? window.indexedDB : null,
    localStorage = typeof window !== 'undefined' ? window.localStorage : null,
  } = {}
) {
  if (!entry || !entry.id) {
    throw new Error('Scan history entry must include a valid id.');
  }

  if (indexedDB) {
    try {
      await putInIndexedDb(entry, indexedDB);
      return await readAllFromIndexedDb(indexedDB);
    } catch {
      // Fall back to localStorage below
    }
  }

  const existing = readFallbackStorage(localStorage).filter((item) => item.id !== entry.id);
  const next = sortHistoryNewestFirst([entry, ...existing]).slice(0, MAX_HISTORY_ITEMS);
  writeFallbackStorage(next, localStorage);
  return next;
}

export async function deleteScanHistoryItem(
  id,
  {
    indexedDB = typeof window !== 'undefined' ? window.indexedDB : null,
    localStorage = typeof window !== 'undefined' ? window.localStorage : null,
  } = {}
) {
  if (indexedDB) {
    try {
      await deleteFromIndexedDb(id, indexedDB);
      return await readAllFromIndexedDb(indexedDB);
    } catch {
      // Fall back to localStorage below
    }
  }

  const next = readFallbackStorage(localStorage).filter((item) => item.id !== id);
  writeFallbackStorage(next, localStorage);
  return next;
}

export async function clearScanHistory({
  indexedDB = typeof window !== 'undefined' ? window.indexedDB : null,
  localStorage = typeof window !== 'undefined' ? window.localStorage : null,
} = {}) {
  if (indexedDB) {
    try {
      await clearIndexedDb(indexedDB);
    } catch {
      // Also clear fallback below
    }
  }

  try {
    localStorage?.removeItem(SCAN_HISTORY_FALLBACK_KEY);
  } catch {
    // Ignore storage removal errors
  }

  return [];
}
