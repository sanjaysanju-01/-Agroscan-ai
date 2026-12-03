import fs from 'node:fs';
import path from 'node:path';

export const KAGGLE_DATASET_SOURCES = [
  {
    datasetRef: 'abdulmaliklodhra/global-crop-disease-risk-prediction-and-solution',
    title: 'Global Crop Disease Risk Prediction & Solution',
    files: [
      'disease_knowledge_base_symptoms_controls.csv',
      'crop_disease_solution_library.csv',
      'country_crop_disease_summary.csv',
      'crop_vulnerability_rankings.csv',
    ],
  },
  {
    datasetRef: 'aliaskarakimbekov/plant-disease-bot-files',
    title: 'Plant Disease Bot Files (PlantVillage 38-Class Taxonomy & Knowledge Base)',
    files: ['class_mapping.json', 'knowledge_base.json'],
  },
  {
    datasetRef: 'ziya07/plant-health-data',
    title: 'Plant-Health-Data (Environmental & Soil Stress Indicators)',
    files: ['plant_health_data.csv'],
  },
];

export class KaggleApiError extends Error {
  constructor(message, status = 502) {
    super(message);
    this.name = 'KaggleApiError';
    this.status = status;
  }
}

/**
 * Downloads a single file from a Kaggle dataset via the official Kaggle v1 REST API.
 */
export async function downloadKaggleDatasetFile({
  kaggleApiToken,
  datasetRef,
  fileName,
  fetchImpl = fetch,
}) {
  if (!kaggleApiToken) {
    throw new KaggleApiError('Missing KAGGLE_API_TOKEN on the server.', 503);
  }

  const encodedPath = fileName
    .split('/')
    .map((segment) => encodeURIComponent(segment))
    .join('/');
  const url = `https://www.kaggle.com/api/v1/datasets/download/${datasetRef}/${encodedPath}`;

  const response = await fetchImpl(url, {
    method: 'GET',
    headers: {
      Authorization: `Bearer ${kaggleApiToken}`,
    },
    redirect: 'follow',
  });

  if (!response.ok) {
    throw new KaggleApiError(
      `Kaggle API returned HTTP ${response.status} while downloading ${datasetRef}/${fileName}.`,
      response.status
    );
  }

  const arrayBuffer = await response.arrayBuffer();
  return Buffer.from(arrayBuffer);
}

/**
 * Downloads all curated plant disease reference files from Kaggle into data/kaggle/raw/.
 */
export async function syncCuratedKaggleDatasets({
  kaggleApiToken,
  outputDir = path.resolve(process.cwd(), 'data', 'kaggle', 'raw'),
  sources = KAGGLE_DATASET_SOURCES,
  fetchImpl = fetch,
} = {}) {
  fs.mkdirSync(outputDir, { recursive: true });
  const downloaded = [];

  for (const source of sources) {
    const safeDirName = source.datasetRef.replace('/', '__');
    const sourceDir = path.join(outputDir, safeDirName);
    fs.mkdirSync(sourceDir, { recursive: true });

    for (const fileName of source.files) {
      const buffer = await downloadKaggleDatasetFile({
        kaggleApiToken,
        datasetRef: source.datasetRef,
        fileName,
        fetchImpl,
      });

      const targetPath = path.join(sourceDir, path.basename(fileName));
      fs.writeFileSync(targetPath, buffer);
      downloaded.push({
        datasetRef: source.datasetRef,
        title: source.title,
        fileName,
        byteSize: buffer.length,
        localPath: targetPath,
      });
    }
  }

  return downloaded;
}
