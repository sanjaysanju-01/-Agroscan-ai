/**
 * Builds contextual general guidance notes when a user shares their plant type
 * and location, without inventing dosages or region-specific legal claims.
 *
 * @param {{
 *   plantType?: string,
 *   growingSetting?: 'edible' | 'ornamental' | 'indoor' | '',
 *   location?: string,
 *   hasProductOptions?: boolean,
 *   language?: 'en' | 'kn',
 * }} params
 * @returns {{ notes: string[], extensionSuggestion: string }}
 */
export function buildContextualGuidance({
  plantType = '',
  growingSetting = '',
  location = '',
  hasProductOptions = true,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const notes = [];
  const trimmedPlant = plantType.trim();
  const trimmedLocation = location.trim();

  if (trimmedPlant) {
    notes.push(
      isKn
        ? `${trimmedPlant} ಸಸ್ಯಕ್ಕೆ ಯಾವುದೇ ಕತ್ತರಿಸುವಿಕೆ, ನೀರಿನ ಬದಲಾವಣೆ ಅಥವಾ ಉತ್ಪನ್ನ ಬಳಸುವ ಮೊದಲು ಅದು ಆ ತಳಿಗೆ ಸುರಕ್ಷಿತವೇ ಎಂಬುದನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.`
        : `For ${trimmedPlant}, verify that any pruning, soil moisture change, or garden product you consider is safe for that exact species or cultivar.`
    );
  }

  if (growingSetting === 'edible') {
    notes.push(
      isKn
        ? hasProductOptions
          ? 'ಇದು ಆಹಾರ ಬೆಳೆಯಾಗಿರುವುದರಿಂದ, ಆಹಾರ ಸಸ್ಯಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನಗಳನ್ನು ಮಾತ್ರ ಬಳಸಿ ಮತ್ತು ಕೊಯ್ಲು ಮಾಡುವ ಮೊದಲು ಲೇಬಲ್‌ನಲ್ಲಿನ ಕಾಯುವ ಅವಧಿಯನ್ನು ಪಾಲಿಸಿ.'
          : 'ಇದು ಆಹಾರ ಬೆಳೆಯಾಗಿರುವುದರಿಂದ, ನೈಸರ್ಗಿಕ ಆರೈಕೆ (ಬುಡಕ್ಕೆ ನೀರು, ಮಲ್ಚ್, ಗಾಳಿ ಸಂಚಾರ) ಬಳಸಿ ಮತ್ತು ಸೇವಿಸುವ ಮೊದಲು ತೊಳೆಯಿರಿ.'
        : hasProductOptions
          ? 'Because this is an edible crop, only use products explicitly labeled for food plants and follow the pre-harvest waiting period on the label before picking.'
          : 'Because this is an edible crop, favor gentle physical care (base watering, mulch, airflow) and wash harvested leaves or fruit with clean water.'
    );
  } else if (growingSetting === 'ornamental') {
    notes.push(
      isKn
        ? 'ಅಲಂಕಾರಿಕ ಹೂವು ಮತ್ತು ಪೊದೆಗಳಿಗೆ, ದಳಗಳು ಸುಡದಂತೆ ಮತ್ತು ಪರಾಗಸ್ಪರ್ಶಕಗಳು ಸುರಕ್ಷಿತವಾಗಿರಲು ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಬೇಡಿ.'
        : 'For ornamental flowers and shrubs, avoid applying oils or sprays to open blooms so petals are not scorched and pollinators stay protected.'
    );
  } else if (growingSetting === 'indoor') {
    notes.push(
      isKn
        ? 'ಒಳಾಂಗಣ ಸಸ್ಯಗಳಿಗೆ, ಬಾಧಿತ ಕುಂಡವನ್ನು ಇತರ ಸಸ್ಯಗಳಿಂದ ದೂರವಿಡಿ, ತಟ್ಟೆಯಲ್ಲಿ ನೀರು ನಿಲ್ಲದಂತೆ ನೋಡಿ ಮತ್ತು ಯಾವುದೇ ಸಿಂಪಡಣೆಯನ್ನು ಹೊರಗೆ ನೆರಳಿನಲ್ಲಿ ಮಾಡಿ.'
        : 'For indoor houseplants, isolate affected pots away from other plants, check drainage saucers for standing water, and apply any treatments outdoors in a shaded, ventilated area.'
    );
  }

  if (trimmedLocation) {
    notes.push(
      isKn
        ? `${trimmedLocation} ಪ್ರದೇಶದ ಹವಾಮಾನ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳು ರೋಗ ಹರಡುವಿಕೆ ಹಾಗೂ ಅನುಮೋದಿತ ಉತ್ಪನ್ನಗಳ ಮೇಲೆ ಪರಿಣಾಮ ಬೀರುತ್ತವೆ—ಖರೀದಿಸುವ ಮೊದಲು ಸ್ಥಳೀಯ ಮಾರ್ಗದರ್ಶನ ಪರಿಶೀಲಿಸಿ.`
        : `Local weather and regulations in ${trimmedLocation} affect both disease spread and which garden products are permitted—check local guidance before buying treatments.`
    );
  }

  const extensionSuggestion = trimmedLocation
    ? isKn
      ? `${trimmedLocation} ಪ್ರದೇಶದಲ್ಲಿ ಲಕ್ಷಣಗಳು ಹೆಚ್ಚುತ್ತಿದ್ದರೆ ಅಥವಾ ಹಲವು ಗಿಡಗಳಿಗೆ ಹರಡುತ್ತಿದ್ದರೆ, ಹತ್ತಿರದ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ, ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.`
      : `If symptoms worsen or spread across multiple plants in ${trimmedLocation}, contact your nearest agricultural extension service, master gardener helpline, or local plant clinic for region-specific advice.`
    : isKn
      ? 'ಗಂಭೀರ ಅಥವಾ ವೇಗವಾಗಿ ಹರಡುವ ಸಮಸ್ಯೆಗಳಿಗೆ, ನಿಮ್ಮ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ, ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರ ಅಥವಾ ಪ್ರಮಾಣೀಕೃತ ಸಸ್ಯ ತಜ್ಞರ ಸಲಹೆ ಪಡೆಯಿರಿ.'
      : 'For severe or fast-spreading problems, consult your local agricultural extension service, master gardener program, or a certified plant specialist.';

  return { notes, extensionSuggestion };
}
