import { validatePlantImageFile } from './fileValidation.js';

export class PlantApiError extends Error {
  constructor(message, { status = 500, code = 'API_ERROR' } = {}) {
    super(message);
    this.name = 'PlantApiError';
    this.status = status;
    this.code = code;
  }
}

export function blobToDataUrl(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ''));
    reader.onerror = () => reject(new Error('Failed to read the selected image file.'));
    reader.readAsDataURL(blob);
  });
}

export async function fetchServiceHealth() {
  try {
    const response = await fetch('/api/health', { method: 'GET' });
    if (!response.ok) {
      return {
        reachable: false,
        configured: false,
        allowDemoFallback: false,
        kaggle: { configured: false, loaded: false, stats: null },
      };
    }
    const data = await response.json();
    return {
      reachable: true,
      configured: Boolean(data.configured),
      provider: data.provider || 'openai',
      model: data.model || '',
      allowDemoFallback: Boolean(data.allowDemoFallback),
      kaggle: data.kaggle || { configured: false, loaded: false, stats: null },
    };
  } catch {
    return {
      reachable: false,
      configured: false,
      allowDemoFallback: false,
      kaggle: { configured: false, loaded: false, stats: null },
    };
  }
}

export async function analyzePlantWithBackend({
  selectedImage,
  plantType = '',
  location = '',
  language = 'en',
}) {
  const isKn = language === 'kn';
  let imageBlob = selectedImage.file || selectedImage.blob || null;

  if (!imageBlob) {
    const sampleResponse = await fetch(selectedImage.previewUrl);
    if (!sampleResponse.ok) {
      throw new PlantApiError(
        isKn
          ? 'ವಿಶ್ಲೇಷಣೆಗಾಗಿ ಆಯ್ಕೆಮಾಡಿದ ಎಲೆಯ ಚಿತ್ರವನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.'
          : 'Could not load the selected leaf image for analysis.',
        { status: 400, code: 'IMAGE_LOAD_FAILED' }
      );
    }
    imageBlob = await sampleResponse.blob();
  }

  const validation = validatePlantImageFile(
    {
      name: selectedImage.fileName,
      type: imageBlob.type,
      size: imageBlob.size,
    },
    language
  );

  if (!validation.valid) {
    throw new PlantApiError(validation.error, { status: 400, code: 'INVALID_IMAGE' });
  }

  const imageDataUrl = await blobToDataUrl(imageBlob);

  let response;
  try {
    response = await fetch('/api/analyze-plant', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        imageDataUrl,
        mimeType: imageBlob.type,
        fileName: selectedImage.fileName,
        plantType,
        location,
        language,
      }),
    });
  } catch {
    throw new PlantApiError(
      isKn
        ? 'PlantCare AI ಬ್ಯಾಕ್‌ಎಂಡ್ ಸರ್ವರ್‌ಗೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಸರ್ವರ್ ಚಾಲನೆಯಲ್ಲಿದೆಯೇ ಎಂದು ಪರಿಶೀಲಿಸಿ.'
        : 'Cannot reach the PlantCare AI backend server. Make sure the API server is running (npm run dev).',
      { status: 503, code: 'SERVER_UNREACHABLE' }
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new PlantApiError(
      data?.error ||
        (isKn
          ? `ವಿಶ್ಲೇಷಣೆ ವಿಫಲವಾಗಿದೆ (HTTP ${response.status}). ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.`
          : `Analysis failed with status ${response.status}. Please try again.`),
      { status: response.status, code: data?.code || 'API_ERROR' }
    );
  }

  if (!data?.analysis) {
    throw new PlantApiError(
      isKn
        ? 'ಸರ್ವರ್ ಖಾಲಿ ವಿಶ್ಲೇಷಣಾ ಫಲಿತಾಂಶವನ್ನು ಕಳುಹಿಸಿದೆ.'
        : 'The server returned an unexpected empty analysis response.',
      { status: 502, code: 'INVALID_RESPONSE' }
    );
  }

  return data.analysis;
}

export async function fetchKnowledgeRecords(query = '') {
  const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : '';
  const response = await fetch(`/api/knowledge${params}`, { method: 'GET' });
  if (!response.ok) {
    throw new Error('Could not load plant disease reference records.');
  }
  return response.json();
}

export async function askPlantCareAssistant({
  question,
  history = [],
  scanContext = null,
  language = 'en',
}) {
  const isKn = language === 'kn';
  let response;
  try {
    response = await fetch('/api/assistant', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        question,
        history,
        scanContext,
        language,
      }),
    });
  } catch {
    throw new PlantApiError(
      isKn
        ? 'PlantCare AI ಸಹಾಯಕ ಸರ್ವರ್‌ಗೆ ಸಂಪರ್ಕಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ.'
        : 'Cannot reach the PlantCare AI assistant server. Check your connection or ensure the backend is running.',
      { status: 503, code: 'SERVER_UNREACHABLE' }
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    throw new PlantApiError(
      data?.error ||
        (isKn
          ? `ಸಹಾಯಕ ವಿನಂತಿ ವಿಫಲವಾಗಿದೆ (HTTP ${response.status}). ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.`
          : `Assistant request failed (HTTP ${response.status}). Please retry.`),
      { status: response.status, code: data?.code || 'ASSISTANT_ERROR' }
    );
  }

  if (!data?.reply?.answer) {
    throw new PlantApiError(
      isKn
        ? 'ಸಹಾಯಕನಿಂದ ಖಾಲಿ ಉತ್ತರ ಬಂದಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.'
        : 'The assistant returned an empty response. Please try again.',
      { status: 502, code: 'INVALID_RESPONSE' }
    );
  }

  return data.reply;
}
