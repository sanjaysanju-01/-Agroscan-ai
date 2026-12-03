export const ACCEPTED_MIME_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
export const ACCEPTED_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp'];
export const MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024; // 10 MB

/**
 * Validates that a selected or dropped file is a supported JPG, PNG, or WEBP
 * image within the size limit.
 * @param {File | null | undefined} file
 * @param {'en' | 'kn'} [language]
 * @returns {{ valid: boolean, error?: string }}
 */
export function validatePlantImageFile(file, language = 'en') {
  const isKn = language === 'kn';

  if (!file) {
    return {
      valid: false,
      error: isKn
        ? 'ಪರಿಶೀಲಿಸಲು ದಯವಿಟ್ಟು ಸಸ್ಯದ ಎಲೆಯ ಫೋಟೋವನ್ನು ಆಯ್ಕೆಮಾಡಿ.'
        : 'Please choose a leaf photo to inspect.',
    };
  }

  const name = (file.name || '').toLowerCase();
  const hasValidExtension = ACCEPTED_EXTENSIONS.some((ext) => name.endsWith(ext));
  const hasValidMime = ACCEPTED_MIME_TYPES.includes(file.type);

  if (!hasValidMime && !hasValidExtension) {
    return {
      valid: false,
      error: isKn
        ? 'ಈ ಫೈಲ್ ಮಾದರಿಗೆ ಬೆಂಬಲವಿಲ್ಲ. ದಯವಿಟ್ಟು JPG, PNG ಅಥವಾ WEBP ಚಿತ್ರವನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'Unsupported file format. Please upload a JPG, PNG, or WEBP image.',
    };
  }

  if (typeof file.size === 'number' && file.size > MAX_FILE_SIZE_BYTES) {
    return {
      valid: false,
      error: isKn
        ? 'ಚಿತ್ರದ ಗಾತ್ರ 10 MB ಗಿಂತ ಹೆಚ್ಚಾಗಿದೆ. ದಯವಿಟ್ಟು ಚಿಕ್ಕ ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ.'
        : 'Image is larger than 10 MB. Please choose a smaller photo.',
    };
  }

  if (typeof file.size === 'number' && file.size === 0) {
    return {
      valid: false,
      error: isKn
        ? 'ಆಯ್ಕೆಮಾಡಿದ ಫೈಲ್ ಖಾಲಿಯಾಗಿದೆ. ದಯವಿಟ್ಟು ಬೇರೆ ಚಿತ್ರ ಆಯ್ಕೆಮಾಡಿ.'
        : 'The selected file appears to be empty. Please choose another image.',
    };
  }

  return { valid: true };
}

/**
 * Formats byte counts into a clean human-readable string.
 * @param {number} bytes
 * @returns {string}
 */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return 'Unknown size';
  if (bytes < 1024) return `${bytes} B`;
  const kb = bytes / 1024;
  if (kb < 1024) return `${kb.toFixed(1)} KB`;
  const mb = kb / 1024;
  return `${mb.toFixed(2)} MB`;
}
