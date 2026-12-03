export const SAMPLE_LEAVES = [
  {
    id: 'early-blight',
    label: 'Tomato Leaf',
    hint: 'Brown rings',
    imageUrl: '/images/sample-early-blight.jpg',
    fileName: 'tomato-leaf-sample.jpg',
  },
  {
    id: 'powdery-mildew',
    label: 'Squash Leaf',
    hint: 'White patches',
    imageUrl: '/images/sample-powdery-mildew.jpg',
    fileName: 'squash-leaf-sample.jpg',
  },
  {
    id: 'healthy',
    label: 'Garden Leaf',
    hint: 'Healthy look',
    imageUrl: '/images/sample-healthy-leaf.jpg',
    fileName: 'healthy-leaf-sample.jpg',
  },
];

const SHARED_SAFETY_GUIDE = {
  people:
    'Wear gardening gloves and eye protection when trimming infected foliage or applying sprays, and wash your hands and tools afterward.',
  pets:
    'Keep dogs, cats, and backyard animals away from treated plants until sprays have completely dried, or follow the wait time on the product label.',
  pollinators:
    'Do not spray open flowers or during peak bee hours; if a treatment is needed, apply in early morning or at dusk when pollinators are inactive.',
  edibleCrops:
    'Confirm any garden product is approved for edible crops, strictly follow the label’s pre-harvest waiting interval, and wash produce thoroughly before eating.',
};

export const DEMO_PROFILES = {
  'early-blight': {
    id: 'early-blight',
    plantName: 'Tomato / Nightshade (possible match)',
    possibleDisease: 'Early Blight (Alternaria fungus)',
    confidence: 78,
    confidenceLabel: 'Moderate visual estimate',
    statusTone: 'warning',
    severity: 'Moderate — Act this week',
    dependsOnContext: true,
    contextPromptReason:
      'Treatment suitability and allowed products depend on your exact plant variety (for example, edible tomatoes vs. ornamentals) and local climate or regulations.',
    summary:
      'Visual patterns resemble early-stage fungal spotting commonly seen on lower leaves after warm, humid weather or water splash. Because nutrient deficiencies and other leaf spots can look similar, treat this as a possible diagnosis rather than a certainty.',
    symptoms: [
      'Dark brown circular spots with subtle concentric target-like rings',
      'Soft yellow halo developing around the older lesions',
      'Discoloration concentrated along mid-to-lower leaf tissue',
    ],
    treatment: {
      immediateSteps: [
        'If the plant is potted, isolate it from nearby healthy tomatoes, peppers, or potatoes to slow spore spread.',
        'Remove badly damaged lower leaves using clean pruners, working from healthiest areas to affected ones.',
        'Place removed leaves in household trash rather than a home compost pile, and wipe pruner blades with rubbing alcohol between plants.',
      ],
      lowRiskOptions: [
        'Water only at the soil line in the morning so lower leaves dry quickly and soil does not splash upward.',
        'Improve airflow by gently thinning crowded inner shoots or staking sprawling stems off the ground.',
        'Add a 2-inch layer of clean straw, shredded leaves, or bark mulch over bare soil to block soil-borne splashback.',
      ],
      productOptions: [
        {
          category: 'Copper-based fungicide (e.g., copper octanoate or fixed copper)',
          highLevelUse:
            'Acts as a protective barrier on remaining healthy foliage to help slow new fungal spores from establishing; it will not heal already browned spots.',
          labelReminder:
            'Only use products labeled for your exact plant, follow all label directions and local regulations, and never exceed label limits.',
        },
        {
          category: 'Biofungicide (e.g., Bacillus subtilis or Bacillus amyloliquefaciens)',
          highLevelUse:
            'Uses beneficial microbes applied as a foliar spray to compete with fungal spores on leaf surfaces as part of an early-season routine.',
          labelReminder:
            'Read the product label carefully for crop eligibility, timing, and local registration rules.',
        },
      ],
      safetyGuidance: SHARED_SAFETY_GUIDE,
      preventionSteps: [
        'Rotate nightshade crops (tomatoes, potatoes, eggplants, peppers) to a new bed next growing season.',
        'Space plants generously and prune lower foliage once plants are established to keep air moving.',
        'Clean up all fallen leaves and stems at the end of the season so spores do not overwinter in the bed.',
      ],
    },
  },
  'powdery-mildew': {
    id: 'powdery-mildew',
    plantName: 'Squash / Cucurbit or Rose (possible match)',
    possibleDisease: 'Powdery Mildew',
    confidence: 82,
    confidenceLabel: 'Likely visual estimate',
    statusTone: 'warning',
    severity: 'Mild to Moderate — Manageable early',
    dependsOnContext: true,
    contextPromptReason:
      'Safe spray choices and temperature sensitivity vary by plant type (such as squash vs. tender herbs) and your local heat and humidity.',
    summary:
      'Pale, flour-like dusty patches across the upper leaf surface are typical of powdery mildew when airflow is limited. Visual inspection alone cannot rule out dust, mineral spray residue, or downy mildew, so consider this a possible diagnosis.',
    symptoms: [
      'White, flour-like powdery spots scattered across the top of the leaf',
      'Light dulling or curling near heavily dusted leaf edges',
      'Dry surface texture rather than wet or water-soaked rot',
    ],
    treatment: {
      immediateSteps: [
        'Move affected container plants away from neighboring squash, cucumbers, or roses to reduce airborne spore spread.',
        'Snip off the most heavily coated older leaves carefully without shaking spores onto healthy growth, and bag them for trash disposal.',
        'Wash hands and disinfect pruners after handling infected foliage.',
      ],
      lowRiskOptions: [
        'Increase airflow and sunlight by trimming crowded surrounding stems and spacing containers farther apart.',
        'Switch strictly to morning soil-level watering and avoid overhead misting.',
        'Clean up nearby weeds that can block breezes and harbor mildew spores.',
      ],
      productOptions: [
        {
          category: 'Potassium bicarbonate garden spray',
          highLevelUse:
            'Changes leaf-surface conditions on contact to help slow powdery mildew patches when applied evenly across upper and lower leaf surfaces.',
          labelReminder:
            'Follow the product label for approved plants, reapplication rules, and local regulations.',
        },
        {
          category: 'Horticultural oil or clarified neem oil (fungicidal/miticidal)',
          highLevelUse:
            'Coats surface fungal growth when applied during cool, shaded hours; avoid applying in hot sunlight or freezing conditions to prevent leaf scorch.',
          labelReminder:
            'Always check the product label for plant sensitivity warnings, edible-crop rules, and local regulations.',
        },
        {
          category: 'Elemental sulfur fungicide (where compatible)',
          highLevelUse:
            'Commonly used protectively against powdery mildew on labeled plants, though some crops (like certain melons/squash or recent oil sprays) are sulfur-sensitive.',
          labelReminder:
            'Check the product label carefully—never combine closely with oils unless the label permits, and follow all local rules.',
        },
      ],
      safetyGuidance: SHARED_SAFETY_GUIDE,
      preventionSteps: [
        'Choose powdery-mildew-resistant seed varieties when planting squash, cucumbers, or pumpkins.',
        'Give vining crops trellises or wider spacing so morning dew dries rapidly.',
        'Check lower shaded leaves weekly during late summer when warm days meet cool nights.',
      ],
    },
  },
  healthy: {
    id: 'healthy',
    plantName: 'Sweet Basil / Garden Foliage (possible match)',
    possibleDisease: 'No obvious disease signs detected',
    confidence: 86,
    confidenceLabel: 'Healthy visual estimate',
    statusTone: 'healthy',
    severity: 'Looks healthy — Continue routine care',
    dependsOnContext: false,
    contextPromptReason:
      'If you still notice wilting, chewed edges, or spots on other leaves not shown in this photo, sharing your plant type and location helps tailor preventive advice.',
    summary:
      'The leaf appears evenly colored with intact edges and firm veining, without clear fungal coatings or necrotic spots. Because hidden pests or root issues may not show on a single leaf photo, treat this as an informational estimate.',
    symptoms: [
      'Uniform vibrant green coloration without yellow halos or dark lesions',
      'Clean leaf surface free of powdery dust or sticky residue',
      'Crisp veins and healthy turgor across the leaf blade',
    ],
    treatment: {
      immediateSteps: [
        'No plant isolation or leaf removal is needed based on this healthy-looking sample.',
        'Quickly check the undersides of a few lower leaves on the same plant to confirm no early spots or tiny insects are hiding out of view.',
      ],
      lowRiskOptions: [
        'Continue steady watering at the soil level when the top inch of soil feels dry.',
        'Maintain good spacing between plants so foliage dries quickly after rain or morning dew.',
        'Keep pruning tools clean between garden beds as a simple sanitation habit.',
      ],
      productOptions: [],
      safetyGuidance: {
        people:
          'No fungicide or pesticide is recommended for healthy foliage—avoid unnecessary sprays.',
        pets:
          'Keeping garden care chemical-free when plants are healthy keeps outdoor spaces safer for curious pets.',
        pollinators:
          'Healthy, unsprayed herbs and garden plants provide safe foraging habitat for bees and beneficial insects.',
        edibleCrops:
          'Always rinse freshly picked leaves and produce with clean water before eating.',
      },
      preventionSteps: [
        'Inspect upper and lower leaf surfaces twice a week during active growth.',
        'Water early in the morning at the root zone and avoid splashing soil onto leaves.',
        'Refresh organic mulch lightly each season to keep moisture steady and soil clean.',
      ],
    },
  },
  'leaf-spot': {
    id: 'leaf-spot',
    plantName: 'Pepper / Ornamental Shrub (possible match)',
    possibleDisease: 'Fungal or Bacterial Leaf Spot',
    confidence: 71,
    confidenceLabel: 'Uncertain visual estimate',
    statusTone: 'caution',
    severity: 'Early warning — Monitor closely',
    dependsOnContext: true,
    contextPromptReason:
      'Fungal and bacterial leaf spots require different care, and approved products depend on whether the plant is edible and what your local region allows.',
    summary:
      'Small scattered spots can stem from several causes, including fungal leaf spot, bacterial speck, water-droplet sunscald, or fertilizer burn. This is a possible diagnosis only—confirming the cause often takes close observation or an expert look.',
    symptoms: [
      'Small tan-to-dark brown spots with slightly irregular borders',
      'Mild yellowing starting near leaf tips or around individual specks',
      'Localized spotting without widespread wilting',
    ],
    treatment: {
      immediateSteps: [
        'Separate affected potted plants from nearby healthy ones if spots are multiplying.',
        'Trim off the worst spotted leaves only if the plant still has plenty of healthy green foliage to sustain growth, and discard clippings in the trash.',
        'Avoid working around wet plants, as touching wet leaves easily spreads bacterial or fungal droplets.',
      ],
      lowRiskOptions: [
        'Switch to gentle morning watering directly at the base of the plant.',
        'Remove fallen spotted leaves and debris from the soil surface around the stem.',
        'Sanitize pruners with rubbing alcohol or a clean wipe between cuts and between plants.',
      ],
      productOptions: [
        {
          category: 'Copper-based bactericide/fungicide',
          highLevelUse:
            'Sometimes used as a protective surface treatment when bacterial or fungal leaf spot threatens spreading, though it cannot reverse damage on existing spots.',
          labelReminder:
            'Confirm on the product label that both your plant species and suspected issue are listed, and follow all label directions and local regulations.',
        },
        {
          category: 'Biofungicide (e.g., Bacillus-based foliar spray)',
          highLevelUse:
            'Provides a low-impact protective barrier against certain fungal leaf spots when applied according to label timing before widespread infection.',
          labelReminder:
            'Follow all label instructions and verify local rules; note that biofungicides generally target fungi rather than bacteria.',
        },
      ],
      safetyGuidance: SHARED_SAFETY_GUIDE,
      preventionSteps: [
        'Start future seasons with certified disease-free seeds or healthy nursery transplants.',
        'Space plants well and avoid overhead sprinklers whenever possible.',
        'Take follow-up photos every 4–5 days to check whether spots are stabilizing or spreading.',
      ],
    },
  },
};

const PROFILE_KEYS = ['early-blight', 'powdery-mildew', 'leaf-spot', 'healthy'];

/**
 * Generates a clearly labeled demo diagnosis and general treatment guidance
 * for either a selected sample leaf or a user-uploaded/captured photo.
 *
 * @param {{ fileName?: string, fileSize?: number, sampleId?: string | null, language?: 'en' | 'kn' }} input
 */
export function getDemoAnalysisForInput({
  fileName = '',
  fileSize = 0,
  sampleId = null,
  language = 'en',
}) {
  const isKn = language === 'kn';
  const disclaimer = isKn
    ? 'ಡೆಮೋ ಮತ್ತು ಸಾಮಾನ್ಯ ಮಾರ್ಗದರ್ಶನ ಸೂಚನೆ: ಈ ಡೆಮೋ ಫಲಿತಾಂಶವು UI ಪರಿಶೀಲನೆಗೆ ಮಾತ್ರ—ಇದು ನೈಜ AI ರೋಗನಿರ್ಣಯ ಅಥವಾ ಪ್ರಮಾಣೀಕೃತ ಚಿಕಿತ್ಸಾ ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಅಲ್ಲ.'
    : 'Demo & General Guidance Disclaimer: No live AI model or verified treatment database is connected right now. All results and treatment suggestions are general educational guidance—not a confirmed diagnosis, dosage prescription, or guarantee of cure.';

  const localizeProfile = (profile) => {
    if (!isKn) return profile;

    if (profile.id === 'early-blight') {
      return {
        ...profile,
        plantName: 'ಟೊಮೇಟೊ / ನೈಟ್‌ಶೇಡ್ (Tomato — ಡೆಮೋ ಅಂದಾಜು)',
        possibleDisease: 'ಅರ್ಲಿ ಬ್ಲೈಟ್ (Early Blight — ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ)',
        confidenceLabel: 'ಮಧ್ಯಮ ದೃಶ್ಯ ಅಂದಾಜು',
        severity: 'ಮಧ್ಯಮ — ಈ ವಾರ ಗಮನಿಸಿ',
        contextPromptReason:
          'ಚಿಕಿತ್ಸೆಯ ಆಯ್ಕೆಗಳು ನಿಮ್ಮ ನಿಖರ ಸಸ್ಯದ ತಳಿ ಮತ್ತು ಸ್ಥಳೀಯ ಹವಾಮಾನ ನಿಯಮಗಳ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತವೆ.',
        summary:
          'ಕೆಳಗಿನ ಎಲೆಗಳ ಮೇಲಿನ ಕಂದು ಚುಕ್ಕೆಗಳು ಮತ್ತು ಹಳದಿ ಅಂಚುಗಳು ಅರ್ಲಿ ಬ್ಲೈಟ್‌ನಂತಹ ಶಿಲೀಂಧ್ರದ ಲಕ್ಷಣಗಳನ್ನು ಹೋಲುತ್ತವೆ. ಇದನ್ನು ಖಚಿತತೆ ಅಲ್ಲದೆ ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯವೆಂದು ಪರಿಗಣಿಸಿ.',
        symptoms: [
          'ವೃತ್ತಾಕಾರದ ಉಂಗುರ ಗುರುತುಗಳಿರುವ ಗಾಢ ಕಂದು ಚುಕ್ಕೆಗಳು',
          'ಹಳೆಯ ಚುಕ್ಕೆಗಳ ಸುತ್ತ ಮೃದು ಹಳದಿ ವಲಯ',
          'ಕೆಳ ಮತ್ತು ಮಧ್ಯ ಎಲೆಗಳಲ್ಲಿ ಬಣ್ಣ ಬದಲಾವಣೆ',
        ],
        treatment: {
          ...profile.treatment,
          immediateSteps: [
            'ಕುಂಡದ ಸಸ್ಯವಾಗಿದ್ದರೆ ಹತ್ತಿರದ ಆರೋಗ್ಯಕರ ಟೊಮೇಟೊ ಅಥವಾ ಮೆಣಸಿನ ಸಸ್ಯಗಳಿಂದ ಪ್ರತ್ಯೇಕಿಸಿ.',
            'ಶುದ್ಧ ಕತ್ತರಿಯಿಂದ ಹೆಚ್ಚು ಬಾಧಿತ ಕೆಳಗಿನ ಎಲೆಗಳನ್ನು ಕತ್ತರಿಸಿ ಕಸದ ಬುಟ್ಟಿಗೆ ಹಾಕಿ (ಕಾಂಪೋಸ್ಟ್ ಮಾಡಬೇಡಿ).',
            'ಕತ್ತರಿಸಿದ ನಂತರ ಕೈಗಳು ಮತ್ತು ಕತ್ತರಿಯನ್ನು ಶುದ್ಧಗೊಳಿಸಿ.',
          ],
          lowRiskOptions: [
            'ಬೆಳಿಗ್ಗೆ ಸಮಯದಲ್ಲಿ ಮಣ್ಣಿನ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ, ಎಲೆಗಳನ್ನು ಒದ್ದೆ ಮಾಡಬೇಡಿ.',
            'ಒತ್ತೊತ್ತಾಗಿರುವ ಕೊಂಬೆಗಳನ್ನು ಸ್ವಲ್ಪ ಕತ್ತರಿಸಿ ಗಾಳಿ ಸಂಚಾರ ಹೆಚ್ಚಿಸಿ.',
            'ಮಣ್ಣಿನ ಸಿಡಿತ ತಡೆಯಲು ಬುಡದ ಸುತ್ತ ಒಣ ಹುಲ್ಲು ಅಥವಾ ಎಲೆಗಳ ಮಲ್ಚ್ ಹಾಕಿ.',
          ],
          productOptions: [
            {
              category: 'ತಾಮ್ರ ಆಧಾರಿತ ಶಿಲೀಂಧ್ರನಾಶಕ (Copper-based fungicide) ಅಥವಾ Bacillus subtilis ಜೈವಿಕ ಸಿಂಪಡಣೆ',
              highLevelUse:
                'ಆರೋಗ್ಯಕರ ಎಲೆಗಳ ಮೇಲೆ ಹೊಸ ಬೀಜಕಗಳು ಹರಡುವುದನ್ನು ನಿಧಾನಗೊಳಿಸಲು ರಕ್ಷಣಾತ್ಮಕ ಪದರವಾಗಿ ಬಳಸಲಾಗುತ್ತದೆ.',
              labelReminder:
                'ನಿಮ್ಮ ಸಸ್ಯಕ್ಕೆ ಅನುಮೋದಿತವಾಗಿದೆಯೇ ಎಂದು ಲೇಬಲ್ ಪರಿಶೀಲಿಸಿ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಪಾಲಿಸಿ; ಡೋಸೇಜ್ ಅಂದಾಜಿಸಬೇಡಿ.',
            },
          ],
          safetyGuidance: {
            people: 'ಎಲೆ ಕತ್ತರಿಸುವಾಗ ಕೈಗವಸು ಮತ್ತು ಕನ್ನಡಕ ಧರಿಸಿ, ನಂತರ ಕೈ ತೊಳೆಯಿರಿ.',
            pets: 'ಸಿಂಪಡಿಸಿದ ಎಲೆಗಳು ಸಂಪೂರ್ಣ ಒಣಗುವವರೆಗೆ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.',
            pollinators: 'ಅರಳಿದ ಹೂವುಗಳ ಮೇಲೆ ಅಥವಾ ಜೇನುನೊಣಗಳು ಸಕ್ರಿಯವಾಗಿರುವಾಗ ಸಿಂಪಡಿಸಬೇಡಿ.',
            edibleCrops: 'ಆಹಾರ ಬೆಳೆಗಳಿಗೆ ಅನುಮೋದಿತ ಉತ್ಪನ್ನವನ್ನು ಮಾತ್ರ ಬಳಸಿ ಮತ್ತು ಕೊಯ್ಲು ಅವಧಿ ಪಾಲಿಸಿ.',
          },
          preventionSteps: [
            'ಮುಂದಿನ ಹಂಗಾಮಿನಲ್ಲಿ ಟೊಮೇಟೊ, ಆಲೂಗಡ್ಡೆ ಬೆಳೆಗಳನ್ನು ಬೇರೆ ಸ್ಥಳದಲ್ಲಿ ಬೆಳೆಯಿರಿ.',
            'ಗಿಡಗಳ ನಡುವೆ ಉತ್ತಮ ಅಂತರ ಮತ್ತು ಗಾಳಿ ಸಂಚಾರ ಕಾಪಾಡಿ.',
          ],
        },
      };
    }

    if (profile.id === 'powdery-mildew') {
      return {
        ...profile,
        plantName: 'ಕುಂಬಳ / ಗುಲಾಬಿ (Squash / Rose — ಡೆಮೋ ಅಂದಾಜು)',
        possibleDisease: 'ಬೂದಿ ರೋಗ (Powdery Mildew — ಸಂಭಾವ್ಯ ರೋಗನಿರ್ಣಯ)',
        confidenceLabel: 'ಹೆಚ್ಚಿನ ದೃಶ್ಯ ಅಂದಾಜು',
        severity: 'ಸೌಮ್ಯದಿಂದ ಮಧ್ಯಮ — ಆರಂಭದಲ್ಲೇ ನಿಯಂತ್ರಿಸಬಹುದು',
        contextPromptReason: 'ಸುರಕ್ಷಿತ ಚಿಕಿತ್ಸೆಯು ಸಸ್ಯದ ವಿಧ ಮತ್ತು ಸ್ಥಳೀಯ ತಾಪಮಾನದ ಮೇಲೆ ಅವಲಂಬಿತವಾಗಿರುತ್ತದೆ.',
        summary:
          'ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಬಿಳಿ ಹಿಟ್ಟಿನಂತಹ ಪುಡಿ ಮಚ್ಚೆಗಳು ಕಡಿಮೆ ಗಾಳಿ ಸಂಚಾರದಲ್ಲಿ ಬೂದಿ ರೋಗದ ಲಕ್ಷಣವನ್ನು ಹೋಲುತ್ತವೆ.',
        symptoms: [
          'ಎಲೆಯ ಮೇಲ್ಮೈಯಲ್ಲಿ ಬಿಳಿ ಹಿಟ್ಟಿನಂತಹ ಪುಡಿ ಪದರ',
          'ಪುಡಿ ಹೆಚ್ಚಿರುವ ಅಂಚುಗಳಲ್ಲಿ ಎಲೆ ಮಡಚುವಿಕೆ',
        ],
        treatment: {
          ...profile.treatment,
          immediateSteps: [
            'ಬಾಧಿತ ಕುಂಡದ ಸಸ್ಯಗಳನ್ನು ಹತ್ತಿರದ ಸಸ್ಯಗಳಿಂದ ದೂರವಿಡಿ.',
            'ಹೆಚ್ಚು ಬೂದಿ ಆವರಿಸಿದ ಹಳೆಯ ಎಲೆಗಳನ್ನು ಬೀಜಕಗಳು ಉದುರದಂತೆ ನಿಧಾನವಾಗಿ ಕತ್ತರಿಸಿ ತೆಗೆಯಿರಿ.',
          ],
          lowRiskOptions: [
            'ಗಿಡಗಳ ನಡುವೆ ಗಾಳಿ ಮತ್ತು ಸೂರ್ಯನ ಬೆಳಕು ಬೀಳುವಂತೆ ಮಾಡಿ.',
            'ಮೇಲಿನಿಂದ ನೀರು ಸಿಂಪಡಿಸುವುದನ್ನು ನಿಲ್ಲಿಸಿ ಬೆಳಿಗ್ಗೆ ಬುಡಕ್ಕೆ ಮಾತ್ರ ನೀರು ಹಾಕಿ.',
          ],
          productOptions: [
            {
              category: 'ಪೊಟ್ಯಾಸಿಯಮ್ ಬೈಕಾರ್ಬನೇಟ್ ಅಥವಾ ಬೇವಿನ ಎಣ್ಣೆ (Neem oil)',
              highLevelUse:
                'ತಂಪಾದ ನೆರಳಿನ ಸಮಯದಲ್ಲಿ ಮೇಲ್ಮೈ ಶಿಲೀಂಧ್ರ ಬೆಳವಣಿಗೆಯನ್ನು ನಿಧಾನಗೊಳಿಸಲು ಬಳಸಲಾಗುತ್ತದೆ.',
              labelReminder: 'ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ತಪ್ಪದೇ ಪಾಲಿಸಿ.',
            },
          ],
          safetyGuidance: {
            people: 'ಕೈಗವಸು ಧರಿಸಿ ಮತ್ತು ನಂತರ ಕೈ ತೊಳೆಯಿರಿ.',
            pets: 'ಸಿಂಪಡಿಸಿದ ಎಲೆಗಳು ಒಣಗುವವರೆಗೆ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.',
            pollinators: 'ಹೂವುಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಬೇಡಿ; ಸಂಜೆ ಅಥವಾ ಮುಂಜಾನೆ ಬಳಸಿ.',
            edibleCrops: 'ಆಹಾರ ಬೆಳೆಗಳ ಲೇಬಲ್ ಸೂಚನೆ ಮತ್ತು ತೊಳೆಯುವ ನಿಯಮ ಪಾಲಿಸಿ.',
          },
          preventionSteps: [
            'ಬೂದಿ ರೋಗ ನಿರೋಧಕ ತಳಿಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.',
            'ಬಳ್ಳಿ ಬೆಳೆಗಳಿಗೆ ಚಪ್ಪರ ಮತ್ತು ಅಂತರ ನೀಡಿ.',
          ],
        },
      };
    }

    if (profile.id === 'healthy') {
      return {
        ...profile,
        plantName: 'ತುಳಸಿ / ತೋಟದ ಎಲೆ (Sweet Basil — ಡೆಮೋ ಅಂದಾಜು)',
        possibleDisease: 'ಯಾವುದೇ ಸ್ಪಷ್ಟ ರೋಗ ಲಕ್ಷಣ ಕಂಡುಬಂದಿಲ್ಲ (ಆರೋಗ್ಯಕರ)',
        confidenceLabel: 'ಆರೋಗ್ಯಕರ ದೃಶ್ಯ ಅಂದಾಜು',
        severity: 'ಆರೋಗ್ಯಕರ — ನಿಯಮಿತ ಆರೈಕೆ ಮುಂದುವರಿಸಿ',
        contextPromptReason: 'ಇತರ ಎಲೆಗಳಲ್ಲಿ ಚುಕ್ಕೆ ಕಂಡರೆ ನಿಮ್ಮ ಸಸ್ಯ ಮತ್ತು ಸ್ಥಳವನ್ನು ನಮೂದಿಸಿ.',
        summary: 'ಎಲೆಯ ಬಣ್ಣ ಸಮವಾಗಿದ್ದು, ಯಾವುದೇ ಬೂಷ್ಟು ಅಥವಾ ಕೊಳೆತ ಚುಕ್ಕೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ.',
        symptoms: ['ಸಮವಾದ ಹಸಿರು ಬಣ್ಣ', 'ಸ್ವಚ್ಛವಾದ ಎಲೆಯ ಮೇಲ್ಮೈ'],
        treatment: {
          ...profile.treatment,
          immediateSteps: ['ಪ್ರತ್ಯೇಕಿಸುವ ಅಗತ್ಯವಿಲ್ಲ; ಕೆಲವು ಕೆಳಗಿನ ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ.'],
          lowRiskOptions: ['ಮಣ್ಣು ಒಣಗಿದಾಗ ಬೆಳಿಗ್ಗೆ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ ಮತ್ತು ಗಾಳಿ ಸಂಚಾರ ಕಾಪಾಡಿ.'],
          productOptions: [],
          safetyGuidance: {
            people: 'ಆರೋಗ್ಯಕರ ಎಲೆಗಳಿಗೆ ಯಾವುದೇ ರಾಸಾಯನಿಕ ಸಿಂಪಡಣೆ ಅಗತ್ಯವಿಲ್ಲ.',
            pets: 'ರಾಸಾಯನಿಕ ರಹಿತ ಆರೈಕೆ ಸಾಕುಪ್ರಾಣಿಗಳಿಗೆ ಸುರಕ್ಷಿತ.',
            pollinators: 'ಸಿಂಪಡಣೆ ಇಲ್ಲದ ಹೂವುಗಳು ಜೇನುನೊಣಗಳಿಗೆ ಸುರಕ್ಷಿತ.',
            edibleCrops: 'ಸೇವಿಸುವ ಮೊದಲು ತಾಜಾ ಎಲೆಗಳನ್ನು ಶುದ್ಧ ನೀರಿನಲ್ಲಿ ತೊಳೆಯಿರಿ.',
          },
          preventionSteps: ['ವಾರಕ್ಕೆ ಎರಡು ಬಾರಿ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.', 'ಬೆಳಿಗ್ಗೆ ಮಣ್ಣಿಗೆ ನೀರು ಹಾಕಿ.'],
        },
      };
    }

    return {
      ...profile,
      plantName: 'ಮೆಣಸಿನ ಸಸ್ಯ / ಪೊದೆ (Pepper / Shrub — ಡೆಮೋ ಅಂದಾಜು)',
      possibleDisease: 'ಸಂಭಾವ್ಯ ಶಿಲೀಂಧ್ರ ಅಥವಾ ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಎಲೆ ಚುಕ್ಕೆ',
      confidenceLabel: 'ಅನಿಶ್ಚಿತ ದೃಶ್ಯ ಅಂದಾಜು',
      severity: 'ಆರಂಭಿಕ ಎಚ್ಚರಿಕೆ — ಗಮನಿಸಿ',
      contextPromptReason: 'ಶಿಲೀಂಧ್ರ ಮತ್ತು ಬ್ಯಾಕ್ಟೀರಿಯಲ್ ಚುಕ್ಕೆಗಳಿಗೆ ಆರೈಕೆ ಭಿನ್ನವಾಗಿರುತ್ತದೆ.',
      summary: 'ಸಣ್ಣ ಚುಕ್ಕೆಗಳು ಶಿಲೀಂಧ್ರ, ಬ್ಯಾಕ್ಟೀರಿಯಾ ಅಥವಾ ಬಿಸಿಲಿನ ಒತ್ತಡದಿಂದ ಬರಬಹುದು.',
      symptoms: ['ಸಣ್ಣ ಕಂದು ಚುಕ್ಕೆಗಳು', 'ಎಲೆಯ ತುದಿಯಲ್ಲಿ ಲಘು ಹಳದಿ ಬಣ್ಣ'],
      treatment: {
        ...profile.treatment,
        immediateSteps: ['ಬಾಧಿತ ಕುಂಡವನ್ನು ಪ್ರತ್ಯೇಕಿಸಿ ಮತ್ತು ಒದ್ದೆ ಎಲೆಗಳನ್ನು ಮುಟ್ಟಬೇಡಿ.'],
        lowRiskOptions: ['ಬಿದ್ದ ಎಲೆಗಳನ್ನು ಸ್ವಚ್ಛಗೊಳಿಸಿ ಮತ್ತು ಬೆಳಿಗ್ಗೆ ಬುಡಕ್ಕೆ ನೀರು ಹಾಕಿ.'],
        productOptions: [
          {
            category: 'ತಾಮ್ರ ಆಧಾರಿತ ರಕ್ಷಣಾತ್ಮಕ ಸಿಂಪಡಣೆ',
            highLevelUse: 'ಹರಡುವಿಕೆಯನ್ನು ತಡೆಯಲು ರಕ್ಷಣಾತ್ಮಕ ಪದರವಾಗಿ ಬಳಸಲಾಗುತ್ತದೆ.',
            labelReminder: 'ಉತ್ಪನ್ನದ ಲೇಬಲ್ ಮತ್ತು ಸ್ಥಳೀಯ ನಿಯಮಗಳನ್ನು ಅನುಸರಿಸಿ.',
          },
        ],
        safetyGuidance: {
          people: 'ಕೈಗವಸು ಧರಿಸಿ ಮತ್ತು ಕತ್ತರಿ ಸ್ವಚ್ಛಗೊಳಿಸಿ.',
          pets: 'ಒಣಗುವವರೆಗೆ ಸಾಕುಪ್ರಾಣಿಗಳನ್ನು ದೂರವಿಡಿ.',
          pollinators: 'ಹೂವುಗಳ ಮೇಲೆ ಸಿಂಪಡಿಸಬೇಡಿ.',
          edibleCrops: 'ಆಹಾರ ಬೆಳೆ ಲೇಬಲ್ ನಿಯಮ ಪಾಲಿಸಿ.',
        },
        preventionSteps: ['ಮೇಲಿನಿಂದ ನೀರು ಹಾಕಬೇಡಿ ಮತ್ತು ಸಸ್ಯಗಳ ನಡುವೆ ಅಂತರ ಬಿಡಿ.'],
      },
    };
  };

  if (sampleId && DEMO_PROFILES[sampleId]) {
    return {
      ...localizeProfile(DEMO_PROFILES[sampleId]),
      isDemo: true,
      isVerifiedDatabase: false,
      inputKind: 'sample',
      analyzedFileName: fileName || `${sampleId}.jpg`,
      expertReminder: disclaimer,
    };
  }

  const lowerName = fileName.toLowerCase();
  let matchedKey = null;

  if (lowerName.includes('blight') || lowerName.includes('tomato')) {
    matchedKey = 'early-blight';
  } else if (lowerName.includes('mildew') || lowerName.includes('powder') || lowerName.includes('squash')) {
    matchedKey = 'powdery-mildew';
  } else if (lowerName.includes('healthy') || lowerName.includes('basil') || lowerName.includes('fresh')) {
    matchedKey = 'healthy';
  } else if (lowerName.includes('spot') || lowerName.includes('pepper')) {
    matchedKey = 'leaf-spot';
  } else {
    let hash = Number(fileSize) || 0;
    for (let i = 0; i < lowerName.length; i += 1) {
      hash = (hash * 31 + lowerName.charCodeAt(i)) >>> 0;
    }
    matchedKey = PROFILE_KEYS[hash % PROFILE_KEYS.length];
  }

  return {
    ...localizeProfile(DEMO_PROFILES[matchedKey]),
    isDemo: true,
    isVerifiedDatabase: false,
    inputKind: 'upload',
    analyzedFileName: fileName || 'Scanned leaf image',
    expertReminder: disclaimer,
  };
}
