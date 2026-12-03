const CROP_KN_MAP = {
  apple: 'ಸೇಬು (Apple)',
  blueberry: 'ಬ್ಲೂಬೆರಿ (Blueberry)',
  cherry: 'ಚೆರ್ರಿ (Cherry)',
  corn: 'ಮೆಕ್ಕೆಜೋಳ (Corn)',
  maize: 'ಮೆಕ್ಕೆಜೋಳ (Maize)',
  grape: 'ದ್ರಾಕ್ಷಿ (Grape)',
  grapes: 'ದ್ರಾಕ್ಷಿ (Grapes)',
  orange: 'ಕಿತ್ತಳೆ (Orange)',
  peach: 'ಪೀಚ್ (Peach)',
  'pepper bell': 'ದೊಣ್ಣೆ ಮೆಣಸಿನಕಾಯಿ (Bell Pepper)',
  pepper: 'ಮೆಣಸಿನಕಾಯಿ (Pepper)',
  potato: 'ಆಲೂಗಡ್ಡೆ (Potato)',
  raspberry: 'ರಾಸ್‌ಬೆರಿ (Raspberry)',
  soybean: 'ಸೋಯಾಬೀನ್ (Soybean)',
  squash: 'ಕುಂಬಳಕಾಯಿ (Squash)',
  strawberry: 'ಸ್ಟ್ರಾಬೆರಿ (Strawberry)',
  tomato: 'ಟೊಮೇಟೊ (Tomato)',
  rice: 'ಭತ್ತ (Rice)',
  wheat: 'ಗೋಧಿ (Wheat)',
};

const DISEASE_KN_MAP = {
  'early blight': 'ಅರ್ಲಿ ಬ್ಲೈಟ್ / ಆರಂಭಿಕ ಅಂಗಮಾರಿ (Early blight)',
  'late blight': 'ಲೇಟ್ ಬ್ಲೈಟ್ / ತಡವಾದ ಅಂಗಮಾರಿ (Late blight)',
  'powdery mildew': 'ಬೂದಿ ರೋಗ (Powdery mildew)',
  'bacterial spot': 'ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಚುಕ್ಕೆ ರೋಗ (Bacterial spot)',
  'septoria leaf spot': 'ಸೆಪ್ಟೋರಿಯಾ ಎಲೆ ಚುಕ್ಕೆ (Septoria leaf spot)',
  'leaf mold': 'ಎಲೆ ಬೂಷ್ಟು (Leaf Mold)',
  'target spot': 'ಟಾರ್ಗೆಟ್ ಸ್ಪಾಟ್ (Target Spot)',
  'spider mites two-spotted spider mite': 'ಜೇಡ ನುಸಿ (Spider mites)',
  'tomato yellow leaf curl virus': 'ಹಳದಿ ಎಲೆ ಸುರುಳಿ ವೈರಸ್ (Yellow Leaf Curl Virus)',
  'tomato mosaic virus': 'ಮೊಸಾಯಿಕ್ ವೈರಸ್ (Mosaic virus)',
  'apple scab': 'ಸೇಬು ಸ್ಕ್ಯಾಬ್ (Apple scab)',
  'black rot': 'ಕಪ್ಪು ಕೊಳೆ ರೋಗ (Black rot)',
  'cedar apple rust': 'ತುಕ್ಕು ರೋಗ (Cedar apple rust)',
  'common rust': 'ಸಾಮಾನ್ಯ ತುಕ್ಕು ರೋಗ (Common rust)',
  'northern leaf blight': 'ಉತ್ತರ ಎಲೆ ಅಂಗಮಾರಿ (Northern Leaf Blight)',
  'leaf scorch': 'ಎಲೆ ಸುಡುವಿಕೆ (Leaf scorch)',
  'cercospora leaf spot gray leaf spot': 'ಬೂದು ಎಲೆ ಚುಕ್ಕೆ (Gray leaf spot)',
  'esca (black measles)': 'ಎಸ್ಕಾ ಕಪ್ಪು ಮಚ್ಚೆ ರೋಗ (Esca / Black Measles)',
  'leaf blight (isariopsis leaf spot)': 'ಎಲೆ ಅಂಗಮಾರಿ (Isariopsis Leaf Spot)',
  'haunglongbing (citrus greening)': 'ಸಿಟ್ರಸ್ ಗ್ರೀನಿಂಗ್ (Citrus greening)',
};

export function formatCropNameKn(cropName) {
  const key = String(cropName || '').toLowerCase().replace(/\s+/g, ' ').trim();
  return CROP_KN_MAP[key] || cropName;
}

export function formatDiseaseNameKn(diseaseName) {
  const key = String(diseaseName || '').toLowerCase().replace(/\s+/g, ' ').trim();
  return DISEASE_KN_MAP[key] || diseaseName;
}

export const KN_DEFAULT_SAFETY = {
  people:
    'ಬಾಧಿತ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸುವಾಗ ಅಥವಾ ಯಾವುದೇ ಸಿಂಪಡಣೆ ಮಾಡುವಾಗ ಕೈಗವಸು ಮತ್ತು ಕಣ್ಣಿನ ರಕ್ಷಣೆ ಧರಿಸಿ; ನಂತರ ಕೈಗಳನ್ನು ಚೆನ್ನಾಗಿ ತೊಳೆಯಿರಿ.',
  pets:
    'ಸಿಂಪಡಿಸಿದ ಎಲೆಗಳು ಸಂಪೂರ್ಣವಾಗಿ ಒಣಗುವವರೆಗೆ ಅಥವಾ ಉತ್ಪನ್ನದ ಲೇಬಲ್‌ನಲ್ಲಿ ತಿಳಿಸಿರುವ ಅವಧಿಯವರೆಗೆ ನಾಯಿ, ಬೆಕ್ಕು ಮತ್ತು ಇತರ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.',
  pollinators:
    'ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಅಥವಾ ಜೇನುನೊಣಗಳು ಸಕ್ರಿಯವಾಗಿರುವ ಸಮಯದಲ್ಲಿ ಸಿಂಪಡಿಸಬೇಡಿ; ಅಗತ್ಯವಿದ್ದರೆ ಮುಂಜಾನೆ ಅಥವಾ ಸಂಜೆ ಸಿಂಪಡಿಸಿ.',
  edibleCrops:
    'ಆಹಾರ ಬೆಳೆಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನವನ್ನು ಮಾತ್ರ ಬಳಸಿ, ಲೇಬಲ್‌ನಲ್ಲಿನ ಕೊಯ್ಲು ಪೂರ್ವ ಕಾಯುವ ಅವಧಿಯನ್ನು ಪಾಲಿಸಿ ಮತ್ತು ತರಕಾರಿ/ಹಣ್ಣುಗಳನ್ನು ಚೆನ್ನಾಗಿ ತೊಳೆದು ಸೇವಿಸಿ.',
};

export const KN_EXPERT_REMINDER =
  'AI ದೃಶ್ಯ ತಪಾಸಣೆ ಸೂಚನೆ: ಇದು ಒಂದೇ ಫೋಟೋ ಆಧಾರಿತ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯವಾಗಿದೆ—ಪ್ರಮಾಣೀಕೃತ ಪ್ರಯೋಗಾಲಯ ಪರೀಕ್ಷೆ ಅಥವಾ ಗುಣಪಡಿಸುವ ಖಾತರಿಯಲ್ಲ. ರೋಗ ತೀವ್ರವಾಗಿದ್ದರೆ ಅಥವಾ ವೇಗವಾಗಿ ಹರಡುತ್ತಿದ್ದರೆ ಸ್ಥಳೀಯ ಕೃಷಿ ವಿಸ್ತರಣಾ ಕೇಂದ್ರ ಅಥವಾ ಸಸ್ಯ ತಜ್ಞರನ್ನು ಸಂಪರ್ಕಿಸಿ.';
