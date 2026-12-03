/**
 * Returns the Web Speech API BCP-47 locale tag for the chosen UI language.
 * @param {'en' | 'kn'} language
 * @returns {'en-US' | 'kn-IN'}
 */
export function getSpeechLocale(language) {
  return language === 'kn' ? 'kn-IN' : 'en-US';
}

/**
 * Returns the browser SpeechRecognition constructor if supported, else null.
 * @param {Window | undefined} win
 */
export function getSpeechRecognitionConstructor(
  win = typeof window !== 'undefined' ? window : undefined
) {
  if (!win) return null;
  return win.SpeechRecognition || win.webkitSpeechRecognition || null;
}

/**
 * Checks whether Web Speech Recognition (voice-to-text) is available.
 * @param {Window | undefined} win
 * @returns {boolean}
 */
export function isSpeechRecognitionSupported(
  win = typeof window !== 'undefined' ? window : undefined
) {
  return Boolean(getSpeechRecognitionConstructor(win));
}

/**
 * Checks whether browser Text-to-Speech (speechSynthesis) is available.
 * @param {Window | undefined} win
 * @returns {boolean}
 */
export function isSpeechSynthesisSupported(
  win = typeof window !== 'undefined' ? window : undefined
) {
  return Boolean(
    win &&
      'speechSynthesis' in win &&
      win.speechSynthesis &&
      typeof win.SpeechSynthesisUtterance === 'function'
  );
}

/**
 * Checks whether speechSynthesis reports a voice matching the selected language.
 * Returns true if voices haven't loaded yet (empty list) so playback is still attempted.
 * @param {'en' | 'kn'} language
 * @param {Window | undefined} win
 */
export function hasSpeechSynthesisVoiceForLanguage(
  language,
  win = typeof window !== 'undefined' ? window : undefined
) {
  if (!isSpeechSynthesisSupported(win)) return false;
  const voices = win.speechSynthesis.getVoices ? win.speechSynthesis.getVoices() : [];
  if (!Array.isArray(voices) || voices.length === 0) return true;
  const prefix = language === 'kn' ? 'kn' : 'en';
  return voices.some((v) => v.lang && v.lang.toLowerCase().startsWith(prefix));
}

/**
 * Maps Web Speech Recognition error codes into friendly user messages.
 * @param {string} errorCode
 * @param {'en' | 'kn'} [language]
 * @returns {string}
 */
export function getFriendlySpeechError(errorCode, language = 'en') {
  const isKn = language === 'kn';

  switch (String(errorCode || '').toLowerCase()) {
    case 'not-allowed':
    case 'service-not-allowed':
      return isKn
        ? 'ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ಬ್ರೌಸರ್ ಸೆಟ್ಟಿಂಗ್‌ಗಳಲ್ಲಿ ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ಕೆಳಗೆ ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ.'
        : 'Microphone permission was denied. You can allow microphone access in your browser settings or type your question below instead.';
    case 'audio-capture':
      return isKn
        ? 'ಈ ಸಾಧನದಲ್ಲಿ ಕಾರ್ಯನಿರ್ವಹಿಸುವ ಮೈಕ್ರೊಫೋನ್ ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ನಿಮ್ಮ ಸಸ್ಯ ಆರೈಕೆ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ.'
        : 'No working microphone was detected on this device. Please type your plant-care question below.';
    case 'no-speech':
      return isKn
        ? 'ಯಾವುದೇ ಧ್ವನಿ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಮಾತನಾಡಲು “ಪ್ಲಾಂಟ್‌ಕೇರ್‌ನೊಂದಿಗೆ ಮಾತನಾಡಿ” ಒತ್ತಿರಿ ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.'
        : 'No speech was heard. Tap "Talk to PlantCare" to try again, or type your question below.';
    case 'language-not-supported':
      return isKn
        ? 'ಈ ಬ್ರೌಸರ್‌ನ ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ಕನ್ನಡ (kn-IN) ಬೆಂಬಲಿಸುವುದಿಲ್ಲ. ನೀವು ಕೆಳಗೆ ಕನ್ನಡದಲ್ಲಿ ಟೈಪ್ ಮಾಡಬಹುದು.'
        : 'Speech recognition does not support the selected language in this browser. You can type your question below.';
    case 'network':
      return isKn
        ? 'ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ಸೇವೆಯನ್ನು ತಲುಪಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಇಂಟರ್ನೆಟ್ ಸಂಪರ್ಕ ಪರಿಶೀಲಿಸಿ ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.'
        : 'Voice recognition could not reach the browser speech service. Check your connection or type your question below.';
    case 'aborted':
      return isKn
        ? 'ಧ್ವನಿ ಆಲಿಸುವಿಕೆ ನಿಲ್ಲಿಸಲಾಗಿದೆ. ನೀವು ಕೆಳಗಿನ ಪಠ್ಯವನ್ನು ತಿದ್ದಬಹುದು ಅಥವಾ ಮತ್ತೆ ಮಾತನಾಡಬಹುದು.'
        : 'Voice listening stopped. You can edit the text below or tap "Talk to PlantCare" again.';
    default:
      return isKn
        ? 'ಈಗ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಲಭ್ಯವಿಲ್ಲ. ನೀವು ಕೆಳಗೆ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು.'
        : 'Voice input is unavailable right now. You can still type your question below.';
  }
}
