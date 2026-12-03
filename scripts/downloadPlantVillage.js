import fs from 'node:fs';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { execFileSync } from 'node:child_process';
import { getServerConfig, loadDotEnv } from '../server/env.js';

loadDotEnv();
const config = getServerConfig();

if (!config.isKaggleConfigured) {
  console.error('ERROR: KAGGLE_API_TOKEN is missing in .env.');
  process.exit(1);
}

const datasetRef = process.env.KAGGLE_IMAGE_DATASET || 'mohitsingh1804/plantvillage';
const rootDir = process.cwd();
const targetDir = path.join(rootDir, 'data', 'kaggle', 'plantvillage');
const zipPath = path.join(rootDir, 'data', 'kaggle', 'plantvillage.zip');
const trainDir = path.join(targetDir, 'PlantVillage', 'train');

if (fs.existsSync(trainDir) && fs.readdirSync(trainDir).length > 0) {
  console.log(`PlantVillage dataset already extracted at ${trainDir}`);
  process.exit(0);
}

fs.mkdirSync(path.dirname(zipPath), { recursive: true });

console.log(`Requesting Kaggle dataset '${datasetRef}' using KAGGLE_API_TOKEN...`);
const res = await fetch(`https://www.kaggle.com/api/v1/datasets/download/${datasetRef}`, {
  headers: { Authorization: `Bearer ${config.kaggleApiToken}` },
  redirect: 'follow',
});

if (!res.ok || !res.body) {
  console.error(`ERROR: Kaggle download failed with HTTP ${res.status}`);
  process.exit(1);
}

const totalBytes = Number(res.headers.get('content-length') || 0);
let downloaded = 0;
let lastBucket = -1;

const nodeStream = Readable.fromWeb(res.body);
nodeStream.on('data', (chunk) => {
  downloaded += chunk.length;
  if (totalBytes > 0) {
    const pct = Math.floor((downloaded * 100) / totalBytes);
    const bucket = Math.floor(pct / 10);
    if (bucket > lastBucket) {
      lastBucket = bucket;
      console.log(
        `  Downloaded ${(downloaded / (1024 * 1024)).toFixed(1)} / ${(totalBytes / (1024 * 1024)).toFixed(1)} MB (${pct}%)`
      );
    }
  }
});

await pipeline(nodeStream, fs.createWriteStream(zipPath));
console.log('Extracting archive...');
fs.mkdirSync(targetDir, { recursive: true });

const pyCmd = process.platform === 'win32' ? 'py' : 'python3';
const pyArgs =
  process.platform === 'win32'
    ? ['-3.13', '-m', 'zipfile', '-e', zipPath, targetDir]
    : ['-m', 'zipfile', '-e', zipPath, targetDir];

execFileSync(pyCmd, pyArgs, { stdio: 'inherit' });
if (fs.existsSync(zipPath)) {
  fs.unlinkSync(zipPath);
}
console.log(`Extracted Kaggle PlantVillage dataset to ${targetDir}`);
