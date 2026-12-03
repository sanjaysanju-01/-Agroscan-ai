/**
 * Checks whether the current browser environment exposes navigator.mediaDevices.getUserMedia.
 * @param {Navigator | undefined} nav
 * @returns {boolean}
 */
export function isCameraApiSupported(nav = typeof navigator !== 'undefined' ? navigator : undefined) {
  return Boolean(nav && nav.mediaDevices && typeof nav.mediaDevices.getUserMedia === 'function');
}

/**
 * Maps browser MediaDevices errors into calm, helpful messages with upload guidance.
 * @param {unknown} error
 * @param {'en' | 'kn'} [language]
 * @returns {string}
 */
export function getFriendlyCameraError(error, language = 'en') {
  const name = error && typeof error === 'object' && 'name' in error ? String(error.name) : '';
  const isKn = language === 'kn';

  switch (name) {
    case 'NotAllowedError':
    case 'PermissionDeniedError':
      return isKn
        ? 'ಕ್ಯಾಮೆರಾ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ಬ್ರೌಸರ್ ಸೆಟ್ಟಿಂಗ್‌ಗಳಲ್ಲಿ ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ನಿಮ್ಮ ಸಾಧನದಿಂದ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'Camera permission was denied. You can allow camera access in your browser settings, or upload a leaf photo from your device instead.';
    case 'NotFoundError':
    case 'DevicesNotFoundError':
      return isKn
        ? 'ಈ ಸಾಧನದಲ್ಲಿ ಕ್ಯಾಮೆರಾ ಕಂಡುಬಂದಿಲ್ಲ. ಬದಲಿಗೆ ನಿಮ್ಮ ಸಾಧನದಿಂದ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'No camera was found on this device. You can upload an existing leaf photo instead.';
    case 'NotReadableError':
    case 'TrackStartError':
      return isKn
        ? 'ನಿಮ್ಮ ಕ್ಯಾಮೆರಾ ಬೇರೆ ಆಪ್‌ನಲ್ಲಿ ಬಳಕೆಯಲ್ಲಿದೆ. ಆ ಆಪ್ ಮುಚ್ಚಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'Your camera appears to be busy in another app. Close the other app to try again, or upload a photo instead.';
    case 'OverconstrainedError':
      return isKn
        ? 'ಕೋರಿದ ಕ್ಯಾಮೆರಾ ಮೋಡ್ ಈ ಸಾಧನದಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'The requested camera view is not available on this device. Please try again or upload a leaf photo.';
    case 'SecurityError':
      return isKn
        ? 'ಕ್ಯಾಮೆರಾ ಪ್ರವೇಶಕ್ಕೆ ಸುರಕ್ಷಿತ ಸಂಪರ್ಕ (HTTPS ಅಥವಾ localhost) ಅಗತ್ಯವಿದೆ. ನೀವು ಕೆಳಗೆ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಬಹುದು.'
        : 'Camera access requires a secure connection (HTTPS or localhost). You can still upload a leaf photo below.';
    default:
      return isKn
        ? 'ಈಗ ನಿಮ್ಮ ಕ್ಯಾಮೆರಾವನ್ನು ತೆರೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಬದಲಿಗೆ ನಿಮ್ಮ ಸಾಧನದಿಂದ ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.'
        : 'We could not open your camera right now. Please upload a leaf photo from your device instead.';
  }
}

/**
 * Toggles between rear ('environment') and front ('user') camera facing modes.
 * @param {'environment' | 'user'} currentMode
 * @returns {'environment' | 'user'}
 */
export function getNextFacingMode(currentMode) {
  return currentMode === 'environment' ? 'user' : 'environment';
}
