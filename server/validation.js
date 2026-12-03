export const ALLOWED_MIME_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
export const MAX_IMAGE_BYTES = 10 * 1024 * 1024; // 10 MB
export const MAX_REQUEST_BYTES = 16 * 1024 * 1024; // Base64 + JSON envelope overhead

/**
 * Verifies basic file signature magic bytes for JPEG, PNG, and WEBP.
 * @param {Buffer} buffer
 * @param {string} mimeType
 * @returns {boolean}
 */
export function matchesImageMagicBytes(buffer, mimeType) {
  if (!Buffer.isBuffer(buffer) || buffer.length < 12) return false;

  if (mimeType === 'image/jpeg') {
    return buffer[0] === 0xff && buffer[1] === 0xd8 && buffer[2] === 0xff;
  }

  if (mimeType === 'image/png') {
    return (
      buffer[0] === 0x89 &&
      buffer[1] === 0x50 &&
      buffer[2] === 0x4e &&
      buffer[3] === 0x47 &&
      buffer[4] === 0x0d &&
      buffer[5] === 0x0a &&
      buffer[6] === 0x1a &&
      buffer[7] === 0x0a
    );
  }

  if (mimeType === 'image/webp') {
    return (
      buffer.subarray(0, 4).toString('ascii') === 'RIFF' &&
      buffer.subarray(8, 12).toString('ascii') === 'WEBP'
    );
  }

  return false;
}

/**
 * Extracts and validates a base64 plant image payload from JSON request input.
 * @param {{ imageDataUrl?: string, imageBase64?: string, mimeType?: string, fileName?: string }} payload
 */
export function validateAnalyzeImagePayload(payload) {
  if (!payload || typeof payload !== 'object') {
    return { valid: false, status: 400, error: 'Request body must be a JSON object.' };
  }

  let mimeType = typeof payload.mimeType === 'string' ? payload.mimeType.trim().toLowerCase() : '';
  let base64Data = typeof payload.imageBase64 === 'string' ? payload.imageBase64.trim() : '';

  if (typeof payload.imageDataUrl === 'string' && payload.imageDataUrl.trim()) {
    const match = /^data:(image\/[a-z0-9.+-]+);base64,([A-Za-z0-9+/=\s]+)$/i.exec(
      payload.imageDataUrl.trim()
    );
    if (!match) {
      return {
        valid: false,
        status: 400,
        error: 'Invalid image data format. Please upload a valid JPG, PNG, or WEBP image.',
      };
    }
    mimeType = match[1].toLowerCase();
    base64Data = match[2].replace(/\s+/g, '');
  }

  if (mimeType === 'image/jpg') {
    mimeType = 'image/jpeg';
  }

  if (!ALLOWED_MIME_TYPES.has(mimeType)) {
    return {
      valid: false,
      status: 415,
      error: 'Unsupported image format. Only JPG, PNG, and WEBP images are accepted.',
    };
  }

  if (!base64Data) {
    return {
      valid: false,
      status: 400,
      error: 'No image data was provided. Please select or capture a leaf photo.',
    };
  }

  const buffer = Buffer.from(base64Data, 'base64');
  if (buffer.length === 0) {
    return {
      valid: false,
      status: 400,
      error: 'The uploaded image is empty. Please choose another photo.',
    };
  }

  if (buffer.length > MAX_IMAGE_BYTES) {
    return {
      valid: false,
      status: 413,
      error: 'Image exceeds the 10 MB limit. Please compress or choose a smaller photo.',
    };
  }

  if (!matchesImageMagicBytes(buffer, mimeType)) {
    return {
      valid: false,
      status: 400,
      error: 'The file content does not match a valid JPG, PNG, or WEBP image.',
    };
  }

  const fileName =
    typeof payload.fileName === 'string' && payload.fileName.trim()
      ? payload.fileName.trim().slice(0, 120)
      : 'leaf-image.jpg';

  return {
    valid: true,
    mimeType,
    base64Data: buffer.toString('base64'),
    byteSize: buffer.length,
    fileName,
  };
}
