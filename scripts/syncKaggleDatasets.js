import path from 'node:path';
import { getServerConfig, loadDotEnv } from '../server/env.js';
import { syncCuratedKaggleDatasets } from '../server/kaggleClient.js';

loadDotEnv();
const config = getServerConfig();

if (!config.isKaggleConfigured) {
  console.error('Error: KAGGLE_API_TOKEN is missing in .env or environment variables.');
  process.exit(1);
}

console.log('Connecting to Kaggle API using server KAGGLE_API_TOKEN...');
const rawDir = path.resolve(process.cwd(), 'data', 'kaggle', 'raw');

try {
  const downloaded = await syncCuratedKaggleDatasets({
    kaggleApiToken: config.kaggleApiToken,
    outputDir: rawDir,
  });

  console.log(`Downloaded ${downloaded.length} Kaggle dataset files into ${rawDir}:`);
  for (const item of downloaded) {
    console.log(`  - ${item.datasetRef}/${item.fileName} (${item.byteSize} bytes)`);
  }
} catch (error) {
  console.error('Failed to sync Kaggle datasets:', error.message);
  process.exit(1);
}
