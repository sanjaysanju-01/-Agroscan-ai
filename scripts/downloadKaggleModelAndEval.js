import fs from 'node:fs';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { getServerConfig, loadDotEnv } from '../server/env.js';

loadDotEnv();
const config = getServerConfig();

if (!config.isKaggleConfigured) {
  console.error('ERROR: KAGGLE_API_TOKEN is missing in .env.');
  process.exit(1);
}

const rootDir = process.cwd();
const modelsDir = path.join(rootDir, 'models');
const evalDir = path.join(rootDir, 'data', 'kaggle', 'eval_plantvillage');
fs.mkdirSync(modelsDir, { recursive: true });
fs.mkdirSync(evalDir, { recursive: true });

const pthTarget = path.join(modelsDir, 'best_resnet34_plantdisease.pth');

if (!fs.existsSync(pthTarget) || fs.statSync(pthTarget).size < 10_000_000) {
  const url =
    'https://www.kaggle.com/api/v1/datasets/download/aliaskarakimbekov/plant-disease-bot-files?fileName=best_resnet34_plantdisease.pth';
  console.log('Downloading Kaggle ResNet-34 PlantVillage weights (81.4 MB)...');

  const res = await fetch(url, {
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
      const bucket = Math.floor(pct / 20);
      if (bucket > lastBucket) {
        lastBucket = bucket;
        console.log(
          `  Downloaded ${(downloaded / (1024 * 1024)).toFixed(1)} / ${(totalBytes / (1024 * 1024)).toFixed(1)} MB (${pct}%)`
        );
      }
    }
  });

  await pipeline(nodeStream, fs.createWriteStream(pthTarget));
  console.log(`Saved ${pthTarget}`);
} else {
  console.log(`Model weights already present at ${pthTarget}`);
}

const headers = { Authorization: `Bearer ${config.kaggleApiToken}` };

async function collectDatasetSamples(datasetRef, regex, maxPages = 15, perClass = 4) {
  const buckets = new Map();
  let pageToken = '';

  for (let p = 0; p < maxPages; p += 1) {
    const listUrl =
      `https://www.kaggle.com/api/v1/datasets/list/${datasetRef}?pageSize=200` +
      (pageToken ? `&pageToken=${encodeURIComponent(pageToken)}` : '');
    const r = await fetch(listUrl, { headers });
    if (!r.ok) break;
    const d = await r.json();

    for (const f of d.datasetFiles || []) {
      const name = f.name || '';
      const m = regex.exec(name);
      if (!m) continue;
      const clsName = m[1];
      const list = buckets.get(clsName) || [];
      if (list.length < perClass) {
        list.push(name);
        buckets.set(clsName, list);
      }
    }

    pageToken = d.nextPageToken || d.nextPageTokenNullable || '';
    if (!pageToken) break;
  }

  return buckets;
}

console.log('Fetching stratified PlantVillage evaluation images from Kaggle...');
const emmarexBuckets = await collectDatasetSamples(
  'emmarex/plantdisease',
  /^PlantVillage\/([^/]+)\/([^/]+\.(?:jpg|jpeg|png))$/i,
  35,
  4
);

let savedCount = 0;
for (const [clsName, files] of emmarexBuckets.entries()) {
  const clsDir = path.join(evalDir, clsName);
  fs.mkdirSync(clsDir, { recursive: true });
  for (const relPath of files) {
    const targetFile = path.join(clsDir, path.basename(relPath));
    if (fs.existsSync(targetFile) && fs.statSync(targetFile).size > 0) {
      savedCount += 1;
      continue;
    }
    const dlUrl = `https://www.kaggle.com/api/v1/datasets/download/emmarex/plantdisease?fileName=${encodeURIComponent(relPath)}`;
    const dlRes = await fetch(dlUrl, { headers, redirect: 'follow' });
    if (dlRes.ok) {
      const buf = Buffer.from(await dlRes.arrayBuffer());
      fs.writeFileSync(targetFile, buf);
      savedCount += 1;
    }
  }
}

console.log(
  `Synced ${savedCount} real PlantVillage validation images across ${emmarexBuckets.size} classes into ${evalDir}`
);
