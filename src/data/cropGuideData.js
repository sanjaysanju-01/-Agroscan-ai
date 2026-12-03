// Auto-generated from verified local Kaggle datasets in data/kaggle/raw
export const CROP_GUIDE_DATA = {
  "sources": {
    "cropLibrary": "abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution",
    "soilHealth": "ziya07/plant-health-data",
    "leafTaxonomy": "aliaskarakimbekov/plant-disease-bot-files (PlantVillage)"
  },
  "soilTotalRows": 1200,
  "soilSummary": {
    "High Stress": {
      "count": 500,
      "moisture": {
        "min": 10,
        "max": 40,
        "avg": 18.1
      },
      "ambientTemp": {
        "min": 18,
        "max": 30,
        "avg": 24
      },
      "soilTemp": {
        "min": 15,
        "max": 25,
        "avg": 19.9
      },
      "humidity": {
        "min": 40,
        "max": 70,
        "avg": 54.4
      },
      "light": {
        "min": 200.6,
        "max": 999.7,
        "avg": 618.7
      },
      "ph": {
        "min": 5.5,
        "max": 7.5,
        "avg": 6.6
      },
      "n": {
        "min": 10,
        "max": 49.7,
        "avg": 27
      },
      "p": {
        "min": 10,
        "max": 50,
        "avg": 29.7
      },
      "k": {
        "min": 10,
        "max": 49.9,
        "avg": 30.3
      }
    },
    "Moderate Stress": {
      "count": 401,
      "moisture": {
        "min": 20,
        "max": 40,
        "avg": 26.6
      },
      "ambientTemp": {
        "min": 18,
        "max": 30,
        "avg": 24.1
      },
      "soilTemp": {
        "min": 15,
        "max": 25,
        "avg": 20.1
      },
      "humidity": {
        "min": 40,
        "max": 70,
        "avg": 55
      },
      "light": {
        "min": 201.7,
        "max": 999.9,
        "avg": 612
      },
      "ph": {
        "min": 5.5,
        "max": 7.5,
        "avg": 6.5
      },
      "n": {
        "min": 15,
        "max": 49.9,
        "avg": 30.5
      },
      "p": {
        "min": 10,
        "max": 50,
        "avg": 30.2
      },
      "k": {
        "min": 10,
        "max": 50,
        "avg": 29.1
      }
    },
    "Healthy": {
      "count": 299,
      "moisture": {
        "min": 30,
        "max": 39.9,
        "avg": 34.9
      },
      "ambientTemp": {
        "min": 18,
        "max": 30,
        "avg": 24
      },
      "soilTemp": {
        "min": 15,
        "max": 25,
        "avg": 19.9
      },
      "humidity": {
        "min": 40.5,
        "max": 69.8,
        "avg": 55.4
      },
      "light": {
        "min": 207.8,
        "max": 996.1,
        "avg": 603.5
      },
      "ph": {
        "min": 5.5,
        "max": 7.5,
        "avg": 6.5
      },
      "n": {
        "min": 20.2,
        "max": 50,
        "avg": 34.8
      },
      "p": {
        "min": 10.1,
        "max": 50,
        "avg": 31.4
      },
      "k": {
        "min": 10.1,
        "max": 50,
        "avg": 31.2
      }
    }
  },
  "crops": [
    {
      "id": "apple",
      "name": "Apple",
      "vulnerabilityRank": 35,
      "meanDiseaseProbability": 0.58,
      "meanYieldLossPercent": 41.1,
      "plantVillageClasses": [
        "Apple___Apple_scab",
        "Apple___Black_rot",
        "Apple___Cedar_apple_rust",
        "Apple___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Apple Scab",
          "diseaseCategory": "Fungal",
          "symptoms": "Olive-brown leaf spots; cracked fruit lesions",
          "affectedPlantPart": "Leaves, Fruit",
          "biologicalControl": "Remove fallen leaves",
          "chemicalControl": "Captan or sulfur fungicide",
          "preventionMethod": "Prune for airflow",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 70
        }
      ]
    },
    {
      "id": "banana",
      "name": "Banana",
      "vulnerabilityRank": 1,
      "meanDiseaseProbability": 0.632,
      "meanYieldLossPercent": 44.4,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Panama Disease",
          "diseaseCategory": "Fungal",
          "symptoms": "Yellowing leaves; vascular discoloration; plant collapse",
          "affectedPlantPart": "Roots, Stem",
          "biologicalControl": "Resistant varieties; quarantine",
          "chemicalControl": "No reliable field chemical cure",
          "preventionMethod": "Avoid contaminated soil movement",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 92
        },
        {
          "diseaseName": "Black Sigatoka",
          "diseaseCategory": "Fungal",
          "symptoms": "Dark leaf streaks; leaf necrosis; small bunches",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves",
          "chemicalControl": "Systemic fungicide rotation",
          "preventionMethod": "Improve spacing and drainage",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 83
        }
      ]
    },
    {
      "id": "barley",
      "name": "Barley",
      "vulnerabilityRank": 23,
      "meanDiseaseProbability": 0.584,
      "meanYieldLossPercent": 41.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Barley Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Barley Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Barley Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "cabbage",
      "name": "Cabbage",
      "vulnerabilityRank": 10,
      "meanDiseaseProbability": 0.603,
      "meanYieldLossPercent": 42.6,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Black Rot",
          "diseaseCategory": "Bacterial",
          "symptoms": "V-shaped yellow lesions; black veins",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Pathogen-free seed; hot water seed treatment",
          "chemicalControl": "Copper-based bactericide",
          "preventionMethod": "Crop rotation; avoid wet handling",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 78
        }
      ]
    },
    {
      "id": "canola",
      "name": "Canola",
      "vulnerabilityRank": 26,
      "meanDiseaseProbability": 0.584,
      "meanYieldLossPercent": 41.3,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Canola Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Canola Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Canola Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "carrot",
      "name": "Carrot",
      "vulnerabilityRank": 22,
      "meanDiseaseProbability": 0.586,
      "meanYieldLossPercent": 41.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Carrot Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Carrot Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Carrot Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "cauliflower",
      "name": "Cauliflower",
      "vulnerabilityRank": 21,
      "meanDiseaseProbability": 0.584,
      "meanYieldLossPercent": 41.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Cauliflower Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Cauliflower Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Cauliflower Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "chickpea",
      "name": "Chickpea",
      "vulnerabilityRank": 7,
      "meanDiseaseProbability": 0.614,
      "meanYieldLossPercent": 43.4,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Ascochyta Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Brown lesions on leaves, stems, pods",
          "affectedPlantPart": "Leaves, Stem, Pods",
          "biologicalControl": "Disease-free seed",
          "chemicalControl": "Seed treatment and fungicide spray",
          "preventionMethod": "Crop rotation and residue management",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 81
        }
      ]
    },
    {
      "id": "chili",
      "name": "Chili",
      "vulnerabilityRank": 12,
      "meanDiseaseProbability": 0.6,
      "meanYieldLossPercent": 42.4,
      "plantVillageClasses": [
        "Pepper,_bell___Bacterial_spot",
        "Pepper,_bell___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Anthracnose",
          "diseaseCategory": "Fungal",
          "symptoms": "Sunken dark fruit lesions; fruit rot",
          "affectedPlantPart": "Fruit",
          "biologicalControl": "Clean seed; remove infected fruits",
          "chemicalControl": "Azoxystrobin or copper fungicide",
          "preventionMethod": "Proper spacing and sanitation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 77
        }
      ]
    },
    {
      "id": "citrus",
      "name": "Citrus",
      "vulnerabilityRank": 11,
      "meanDiseaseProbability": 0.604,
      "meanYieldLossPercent": 42.5,
      "plantVillageClasses": [
        "Orange___Haunglongbing_(Citrus_greening)"
      ],
      "problems": [
        {
          "diseaseName": "Citrus Canker",
          "diseaseCategory": "Bacterial",
          "symptoms": "Raised corky lesions with yellow halo",
          "affectedPlantPart": "Leaves, Fruit",
          "biologicalControl": "Windbreaks and sanitation",
          "chemicalControl": "Copper sprays",
          "preventionMethod": "Use disease-free nursery plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 79
        }
      ]
    },
    {
      "id": "cocoa",
      "name": "Cocoa",
      "vulnerabilityRank": 20,
      "meanDiseaseProbability": 0.584,
      "meanYieldLossPercent": 41.6,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Cocoa Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Cocoa Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Cocoa Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "coffee",
      "name": "Coffee",
      "vulnerabilityRank": 6,
      "meanDiseaseProbability": 0.616,
      "meanYieldLossPercent": 43.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Coffee Leaf Rust",
          "diseaseCategory": "Fungal",
          "symptoms": "Orange powdery spots under leaves; defoliation",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Resistant varieties and shade management",
          "chemicalControl": "Triazole fungicide",
          "preventionMethod": "Monitor during humid periods",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 82
        }
      ]
    },
    {
      "id": "cotton",
      "name": "Cotton",
      "vulnerabilityRank": 2,
      "meanDiseaseProbability": 0.626,
      "meanYieldLossPercent": 44.1,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Cotton Wilt",
          "diseaseCategory": "Fungal",
          "symptoms": "Wilting leaves; vascular browning; stunted growth",
          "affectedPlantPart": "Roots, Stem",
          "biologicalControl": "Resistant varieties and bioagents",
          "chemicalControl": "Carbendazim soil drench",
          "preventionMethod": "Crop rotation and soil sanitation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        },
        {
          "diseaseName": "Cotton Leaf Curl Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Leaf curling; vein thickening; stunting",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Manage whitefly vectors",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use resistant varieties and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 86
        }
      ]
    },
    {
      "id": "cucumber",
      "name": "Cucumber",
      "vulnerabilityRank": 16,
      "meanDiseaseProbability": 0.592,
      "meanYieldLossPercent": 42.1,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Downy Mildew",
          "diseaseCategory": "Fungal/Oomycete",
          "symptoms": "Yellow angular spots; gray mold underside",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Resistant varieties and airflow",
          "chemicalControl": "Copper/mancozeb",
          "preventionMethod": "Avoid prolonged leaf wetness",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 74
        }
      ]
    },
    {
      "id": "eggplant",
      "name": "Eggplant",
      "vulnerabilityRank": 28,
      "meanDiseaseProbability": 0.582,
      "meanYieldLossPercent": 41.4,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Phomopsis Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Leaf spots; stem cankers; fruit rot",
          "affectedPlantPart": "Leaves, Stem, Fruit",
          "biologicalControl": "Disease-free seed; sanitation",
          "chemicalControl": "Mancozeb or copper fungicide",
          "preventionMethod": "Remove infected debris",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 71
        }
      ]
    },
    {
      "id": "garlic",
      "name": "Garlic",
      "vulnerabilityRank": 19,
      "meanDiseaseProbability": 0.585,
      "meanYieldLossPercent": 41.6,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Garlic Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Garlic Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Garlic Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "grapes",
      "name": "Grapes",
      "vulnerabilityRank": 13,
      "meanDiseaseProbability": 0.599,
      "meanYieldLossPercent": 42.5,
      "plantVillageClasses": [
        "Grape___Black_rot",
        "Grape___Esca_(Black_Measles)",
        "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
        "Grape___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Downy Mildew",
          "diseaseCategory": "Fungal/Oomycete",
          "symptoms": "Oil spots on leaves; white downy growth",
          "affectedPlantPart": "Leaves, Fruit",
          "biologicalControl": "Canopy management and sanitation",
          "chemicalControl": "Copper or metalaxyl fungicide",
          "preventionMethod": "Avoid dense canopy and wet leaves",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 76
        }
      ]
    },
    {
      "id": "groundnut",
      "name": "Groundnut",
      "vulnerabilityRank": 17,
      "meanDiseaseProbability": 0.586,
      "meanYieldLossPercent": 41.6,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Tikka Leaf Spot",
          "diseaseCategory": "Fungal",
          "symptoms": "Brown/black leaf spots; defoliation",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Resistant cultivars; crop rotation",
          "chemicalControl": "Mancozeb or chlorothalonil",
          "preventionMethod": "Remove infected residues",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 72
        }
      ]
    },
    {
      "id": "guava",
      "name": "Guava",
      "vulnerabilityRank": 30,
      "meanDiseaseProbability": 0.581,
      "meanYieldLossPercent": 41.3,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Guava Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Guava Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Guava Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "lentil",
      "name": "Lentil",
      "vulnerabilityRank": 37,
      "meanDiseaseProbability": 0.574,
      "meanYieldLossPercent": 40.8,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Lentil Rust",
          "diseaseCategory": "Fungal",
          "symptoms": "Orange pustules; leaf drop; poor pod filling",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Resistant varieties",
          "chemicalControl": "Triazole fungicide",
          "preventionMethod": "Avoid late sowing in humid zones",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 67
        }
      ]
    },
    {
      "id": "maize",
      "name": "Maize",
      "vulnerabilityRank": 33,
      "meanDiseaseProbability": 0.578,
      "meanYieldLossPercent": 41.1,
      "plantVillageClasses": [
        "Corn___Cercospora_leaf_spot Gray_leaf_spot",
        "Corn___Common_rust",
        "Corn___Northern_Leaf_Blight",
        "Corn___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Northern Corn Leaf Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Long gray-green cigar-shaped lesions; leaf drying",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Residue management; resistant hybrids",
          "chemicalControl": "Mancozeb or strobilurin fungicide",
          "preventionMethod": "Rotate crops and avoid infected residues",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 73
        },
        {
          "diseaseName": "Maize Smut",
          "diseaseCategory": "Fungal",
          "symptoms": "Swollen gray galls on ears and tassels",
          "affectedPlantPart": "Ear, Tassel",
          "biologicalControl": "Remove galls before rupture",
          "chemicalControl": "Seed treatment where recommended",
          "preventionMethod": "Use resistant hybrids and avoid plant injury",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        }
      ]
    },
    {
      "id": "mango",
      "name": "Mango",
      "vulnerabilityRank": 9,
      "meanDiseaseProbability": 0.606,
      "meanYieldLossPercent": 42.9,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Anthracnose",
          "diseaseCategory": "Fungal",
          "symptoms": "Black spots on flowers and fruits; blossom blight",
          "affectedPlantPart": "Flowers, Fruit",
          "biologicalControl": "Pruning and sanitation",
          "chemicalControl": "Copper or azoxystrobin spray",
          "preventionMethod": "Improve orchard airflow",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 78
        }
      ]
    },
    {
      "id": "millet",
      "name": "Millet",
      "vulnerabilityRank": 18,
      "meanDiseaseProbability": 0.583,
      "meanYieldLossPercent": 41.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Millet Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Millet Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Millet Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "mung-bean",
      "name": "Mung Bean",
      "vulnerabilityRank": 29,
      "meanDiseaseProbability": 0.583,
      "meanYieldLossPercent": 41.4,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Mung Bean Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Mung Bean Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Mung Bean Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "okra",
      "name": "Okra",
      "vulnerabilityRank": 27,
      "meanDiseaseProbability": 0.582,
      "meanYieldLossPercent": 41.4,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Okra Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Okra Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Okra Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "onion",
      "name": "Onion",
      "vulnerabilityRank": 32,
      "meanDiseaseProbability": 0.579,
      "meanYieldLossPercent": 41.1,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Downy Mildew",
          "diseaseCategory": "Fungal/Oomycete",
          "symptoms": "Purple-gray fuzzy growth; leaf collapse",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Improve air circulation",
          "chemicalControl": "Mancozeb or metalaxyl",
          "preventionMethod": "Avoid overhead irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 69
        }
      ]
    },
    {
      "id": "pea",
      "name": "Pea",
      "vulnerabilityRank": 25,
      "meanDiseaseProbability": 0.584,
      "meanYieldLossPercent": 41.4,
      "plantVillageClasses": [
        "Peach___Bacterial_spot",
        "Peach___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Pea Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Pea Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Pea Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "pomegranate",
      "name": "Pomegranate",
      "vulnerabilityRank": 31,
      "meanDiseaseProbability": 0.583,
      "meanYieldLossPercent": 41.3,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Pomegranate Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Pomegranate Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Pomegranate Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "potato",
      "name": "Potato",
      "vulnerabilityRank": 5,
      "meanDiseaseProbability": 0.616,
      "meanYieldLossPercent": 43.6,
      "plantVillageClasses": [
        "Potato___Early_blight",
        "Potato___Late_blight",
        "Potato___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Late Blight",
          "diseaseCategory": "Fungal/Oomycete",
          "symptoms": "Dark water-soaked leaf spots; white mold; tuber rot",
          "affectedPlantPart": "Leaves, Tuber",
          "biologicalControl": "Certified seed; remove infected plants",
          "chemicalControl": "Mancozeb/metalaxyl",
          "preventionMethod": "Avoid overhead irrigation and ensure spacing",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 90
        },
        {
          "diseaseName": "Early Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Brown concentric ring spots; yellowing leaves",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Crop rotation; balanced nutrition",
          "chemicalControl": "Chlorothalonil or copper fungicide",
          "preventionMethod": "Remove crop debris and avoid plant stress",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 74
        }
      ]
    },
    {
      "id": "rice",
      "name": "Rice",
      "vulnerabilityRank": 4,
      "meanDiseaseProbability": 0.618,
      "meanYieldLossPercent": 43.6,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Rice Blast",
          "diseaseCategory": "Fungal",
          "symptoms": "Diamond-shaped lesions; neck rot; empty panicles",
          "affectedPlantPart": "Leaves, Panicle",
          "biologicalControl": "Resistant varieties; Trichoderma",
          "chemicalControl": "Tricyclazole or azoxystrobin",
          "preventionMethod": "Balanced fertilizer and field drainage",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 84
        },
        {
          "diseaseName": "Bacterial Leaf Blight",
          "diseaseCategory": "Bacterial",
          "symptoms": "Water-soaked stripes; yellowing leaf edges; wilting seedlings",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Clean seed; resistant cultivars",
          "chemicalControl": "Copper-based bactericide",
          "preventionMethod": "Avoid excessive nitrogen and contaminated water",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 76
        },
        {
          "diseaseName": "Rice Tungro Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Orange-yellow discoloration; stunting; poor tillering",
          "affectedPlantPart": "Whole plant",
          "biologicalControl": "Control green leafhopper vectors",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Plant resistant varieties and synchronize planting",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 82
        }
      ]
    },
    {
      "id": "sorghum",
      "name": "Sorghum",
      "vulnerabilityRank": 24,
      "meanDiseaseProbability": 0.583,
      "meanYieldLossPercent": 41.5,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Sorghum Leaf Spot",
          "diseaseCategory": "Fungal/Bacterial",
          "symptoms": "Circular leaf spots; yellow halos; reduced photosynthesis",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected leaves; improve airflow",
          "chemicalControl": "Copper or broad-spectrum fungicide",
          "preventionMethod": "Field sanitation and crop rotation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 62
        },
        {
          "diseaseName": "Sorghum Root Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Poor root growth; yellowing; wilting",
          "affectedPlantPart": "Roots",
          "biologicalControl": "Improve drainage; Trichoderma",
          "chemicalControl": "Soil fungicide as per advisory",
          "preventionMethod": "Avoid over-irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 66
        },
        {
          "diseaseName": "Sorghum Mosaic Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Mottled leaves; stunting; distorted growth",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Vector management",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use virus-free seed and remove infected plants",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 80
        }
      ]
    },
    {
      "id": "soybean",
      "name": "Soybean",
      "vulnerabilityRank": 8,
      "meanDiseaseProbability": 0.612,
      "meanYieldLossPercent": 43.4,
      "plantVillageClasses": [
        "Soybean___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Soybean Rust",
          "diseaseCategory": "Fungal",
          "symptoms": "Small brown lesions; premature defoliation",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Early monitoring; resistant varieties",
          "chemicalControl": "Triazole/strobilurin fungicide",
          "preventionMethod": "Avoid late planting in high-risk zones",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 81
        }
      ]
    },
    {
      "id": "sugarcane",
      "name": "Sugarcane",
      "vulnerabilityRank": 14,
      "meanDiseaseProbability": 0.595,
      "meanYieldLossPercent": 42.2,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Red Rot",
          "diseaseCategory": "Fungal",
          "symptoms": "Reddening of cane internodes; sour smell; drying leaves",
          "affectedPlantPart": "Stem",
          "biologicalControl": "Healthy seed cane; hot water treatment",
          "chemicalControl": "Carbendazim sett treatment",
          "preventionMethod": "Avoid infected setts and rotate crops",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 79
        },
        {
          "diseaseName": "Smut",
          "diseaseCategory": "Fungal",
          "symptoms": "Black whip-like structure; thin stalks; reduced yield",
          "affectedPlantPart": "Shoot",
          "biologicalControl": "Disease-free seed cane",
          "chemicalControl": "Fungicide sett treatment",
          "preventionMethod": "Rogue infected clumps",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 72
        }
      ]
    },
    {
      "id": "sunflower",
      "name": "Sunflower",
      "vulnerabilityRank": 34,
      "meanDiseaseProbability": 0.578,
      "meanYieldLossPercent": 41.1,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Downy Mildew",
          "diseaseCategory": "Fungal/Oomycete",
          "symptoms": "Chlorotic leaves; white growth underside; stunting",
          "affectedPlantPart": "Leaves, Stem",
          "biologicalControl": "Resistant hybrids; seed treatment",
          "chemicalControl": "Metalaxyl seed treatment",
          "preventionMethod": "Avoid waterlogging",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 69
        }
      ]
    },
    {
      "id": "tea",
      "name": "Tea",
      "vulnerabilityRank": 36,
      "meanDiseaseProbability": 0.574,
      "meanYieldLossPercent": 40.9,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Tea Blister Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Translucent spots; blister-like leaf lesions",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Remove infected shoots",
          "chemicalControl": "Copper oxychloride or systemic fungicide",
          "preventionMethod": "Improve pruning and sanitation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 68
        }
      ]
    },
    {
      "id": "tomato",
      "name": "Tomato",
      "vulnerabilityRank": 3,
      "meanDiseaseProbability": 0.622,
      "meanYieldLossPercent": 43.8,
      "plantVillageClasses": [
        "Tomato___Bacterial_spot",
        "Tomato___Early_blight",
        "Tomato___Late_blight",
        "Tomato___Leaf_Mold",
        "Tomato___Septoria_leaf_spot",
        "Tomato___Spider_mites Two-spotted_spider_mite",
        "Tomato___Target_Spot",
        "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
        "Tomato___Tomato_mosaic_virus",
        "Tomato___healthy"
      ],
      "problems": [
        {
          "diseaseName": "Tomato Early Blight",
          "diseaseCategory": "Fungal",
          "symptoms": "Target-like brown spots; leaf yellowing; fruit lesions",
          "affectedPlantPart": "Leaves, Fruit",
          "biologicalControl": "Remove infected leaves; compost management",
          "chemicalControl": "Copper or chlorothalonil spray",
          "preventionMethod": "Crop rotation and mulch",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 75
        },
        {
          "diseaseName": "Tomato Yellow Leaf Curl Virus",
          "diseaseCategory": "Viral",
          "symptoms": "Yellow curled leaves; stunting; flower drop",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Whitefly management; resistant hybrids",
          "chemicalControl": "No direct cure",
          "preventionMethod": "Use insect-proof nursery",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 88
        },
        {
          "diseaseName": "Bacterial Wilt",
          "diseaseCategory": "Bacterial",
          "symptoms": "Sudden wilting; brown vascular tissue; plant death",
          "affectedPlantPart": "Stem, Roots",
          "biologicalControl": "Grafting and resistant rootstock",
          "chemicalControl": "Soil treatment where permitted",
          "preventionMethod": "Crop rotation and clean irrigation",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 85
        }
      ]
    },
    {
      "id": "wheat",
      "name": "Wheat",
      "vulnerabilityRank": 15,
      "meanDiseaseProbability": 0.594,
      "meanYieldLossPercent": 42.1,
      "plantVillageClasses": [],
      "problems": [
        {
          "diseaseName": "Wheat Rust",
          "diseaseCategory": "Fungal",
          "symptoms": "Orange/yellow pustules on leaves; weak stems; reduced grain filling",
          "affectedPlantPart": "Leaves, Stem",
          "biologicalControl": "Resistant varieties; crop rotation",
          "chemicalControl": "Propiconazole or tebuconazole",
          "preventionMethod": "Remove volunteer wheat and monitor early",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 78
        },
        {
          "diseaseName": "Powdery Mildew",
          "diseaseCategory": "Fungal",
          "symptoms": "White powdery growth on leaves; yellowing; poor tillering",
          "affectedPlantPart": "Leaves",
          "biologicalControl": "Resistant varieties; balanced nitrogen",
          "chemicalControl": "Sulfur or triazole fungicide",
          "preventionMethod": "Avoid dense sowing and improve airflow",
          "advisoryNote": "Use local agricultural extension guidance before applying any chemical.",
          "baseSeverityIndex": 70
        }
      ]
    }
  ]
};
