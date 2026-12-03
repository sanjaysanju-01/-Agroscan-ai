export const PREVENTION_TIPS = [
  {
    id: 'watering',
    title: 'Water the soil, not the leaves',
    summary:
      'Splashy overhead watering keeps foliage damp for hours, which helps fungal spores sprout and spread between nearby plants.',
    action: 'Water early in the morning at the base of the stem so excess moisture dries quickly.',
    icon: 'droplets',
  },
  {
    id: 'airflow',
    title: 'Give plants room to breathe',
    summary:
      'Crowded stems trap humidity around lower leaves. Good spacing and light pruning keep air moving naturally.',
    action: 'Trim crowded inner shoots and leave recommended spacing between beds or pots.',
    icon: 'wind',
  },
  {
    id: 'inspect',
    title: 'Check leaves twice a week',
    summary:
      'Early spots and tiny pests often start on the undersides of older lower leaves days before the whole plant looks stressed.',
    action: 'Flip a few lower leaves when you water and remove damaged leaves promptly.',
    icon: 'search',
  },
];

export const COMMON_DISEASES = [
  {
    id: 'powdery-mildew',
    name: 'Powdery Mildew',
    category: 'Fungal',
    plants: 'Squash, cucumbers, roses, zinnias',
    signs: 'White or pale gray flour-like patches dusting the upper leaf surface and stems.',
    nextStep: 'Improve airflow, avoid overhead watering, and prune heavily coated leaves.',
    riskNote: 'Common in warm days with cool, humid nights.',
  },
  {
    id: 'early-blight',
    name: 'Early Blight',
    category: 'Fungal',
    plants: 'Tomatoes, potatoes, peppers',
    signs: 'Dark brown spots with faint target-like rings and yellow halos, starting on older lower leaves.',
    nextStep: 'Snip off affected lower leaves, mulch bare soil to stop splashback, and rotate crops next season.',
    riskNote: 'Spreads quickly after rain splash or wet foliage.',
  },
  {
    id: 'leaf-spot',
    name: 'Leaf Spot',
    category: 'Fungal / Bacterial',
    plants: 'Leafy greens, strawberries, fruit trees',
    signs: 'Small round or irregular tan, brown, or black spots that may merge as the leaf ages.',
    nextStep: 'Clear fallen debris around the plant base and disinfect pruners between plants.',
    riskNote: 'Look-alikes include sunscald and fertilizer burn.',
  },
  {
    id: 'root-stress',
    name: 'Overwatering & Root Stress',
    category: 'Care / Environment',
    plants: 'Potted herbs, houseplants, seedlings',
    signs: 'Soft yellowing lower leaves, drooping even when soil feels soggy, and mushy dark roots.',
    nextStep: 'Check pot drainage holes and let the top inch of soil dry before watering again.',
    riskNote: 'Not infectious, though stressed roots invite secondary rot.',
  },
];
