import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { getServerConfig, loadDotEnv } from './env.js';
import { MAX_REQUEST_BYTES, validateAnalyzeImagePayload } from './validation.js';
import {
  AiServiceError,
  analyzePlantWithAI,
} from './aiClient.js';
import { answerPlantCareQuestion } from './assistantClient.js';
import { analyzePlantWithLocalModel } from './localMlClient.js';
import { loadKaggleKnowledgeBase, searchKnowledgeBase } from './knowledgeBase.js';

const STATIC_MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
};

function sendJson(res, statusCode, body) {
  const json = JSON.stringify(body);
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(json);
}

function readJsonBody(req, maxBytes) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let totalBytes = 0;

    req.on('data', (chunk) => {
      totalBytes += chunk.length;
      if (totalBytes > maxBytes) {
        reject(new AiServiceError('Request payload is too large (max 10 MB image).', 413, 'PAYLOAD_TOO_LARGE'));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });

    req.on('end', () => {
      try {
        const text = Buffer.concat(chunks).toString('utf8');
        resolve(JSON.parse(text || '{}'));
      } catch {
        reject(new AiServiceError('Invalid JSON request body.', 400, 'INVALID_JSON'));
      }
    });

    req.on('error', () => {
      reject(new AiServiceError('Error reading request body.', 400, 'REQUEST_READ_ERROR'));
    });
  });
}

function serveStaticFile(res, distDir, reqPath) {
  const safePath = path.normalize(reqPath === '/' ? '/index.html' : reqPath).replace(/^(\.\.[/\\])+/, '');
  let targetPath = path.join(distDir, safePath);

  if (!targetPath.startsWith(distDir) || !fs.existsSync(targetPath) || fs.statSync(targetPath).isDirectory()) {
    targetPath = path.join(distDir, 'index.html');
  }

  if (!fs.existsSync(targetPath)) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not found. Run "npm run build" to generate dist/ for production.');
    return;
  }

  const ext = path.extname(targetPath).toLowerCase();
  const contentType = STATIC_MIME_TYPES[ext] || 'application/octet-stream';
  res.writeHead(200, { 'Content-Type': contentType });
  fs.createReadStream(targetPath).pipe(res);
}

/**
 * Creates the HTTP request handler (exported for unit tests as well as server startup).
 */
export function createRequestHandler({
  config = getServerConfig(),
  analyzeFn = analyzePlantWithAI,
  assistantFn = answerPlantCareQuestion,
  knowledgeBase = loadKaggleKnowledgeBase(),
  distDir = path.resolve(process.cwd(), 'dist'),
} = {}) {
  return async (req, res) => {
    const rawUrl = req.url || '/';
    const parsedUrl = new URL(rawUrl, 'http://localhost');
    const urlPath = parsedUrl.pathname;

    if (req.method === 'GET' && urlPath === '/api/health') {
      sendJson(res, 200, {
        ok: true,
        configured: config.isConfigured,
        provider: config.provider,
        model: config.model,
        allowDemoFallback: config.allowDemoFallback,
        kaggle: {
          configured: config.isKaggleConfigured,
          loaded: Boolean(knowledgeBase?.loaded),
          stats: knowledgeBase?.stats || null,
          datasetSources: knowledgeBase?.datasetSources || [],
        },
      });
      return;
    }

    if (req.method === 'GET' && urlPath === '/api/knowledge') {
      const q = parsedUrl.searchParams.get('q') || '';
      const records = searchKnowledgeBase(knowledgeBase, q, 12);
      sendJson(res, 200, {
        loaded: Boolean(knowledgeBase?.loaded),
        stats: knowledgeBase?.stats || null,
        datasetSources: knowledgeBase?.datasetSources || [],
        records,
      });
      return;
    }

    if (req.method === 'POST' && urlPath === '/api/analyze-plant') {
      try {
        const body = await readJsonBody(req, MAX_REQUEST_BYTES);
        const validation = validateAnalyzeImagePayload(body);

        if (!validation.valid) {
          sendJson(res, validation.status, {
            error: validation.error,
            code: 'INVALID_IMAGE',
          });
          return;
        }

        const language = body.language === 'kn' ? 'kn' : 'en';

        const analysis =
          config.provider === 'local-kaggle-ml' && analyzeFn === analyzePlantWithAI
            ? await analyzePlantWithLocalModel({
                base64Data: validation.base64Data,
                mimeType: validation.mimeType,
                fileName: validation.fileName,
                language,
                knowledgeBase,
              })
            : await analyzeFn({
                config,
                base64Data: validation.base64Data,
                mimeType: validation.mimeType,
                fileName: validation.fileName,
                plantType: typeof body.plantType === 'string' ? body.plantType : '',
                location: typeof body.location === 'string' ? body.location : '',
                language,
                knowledgeBase,
              });

        sendJson(res, 200, { analysis });
      } catch (error) {
        if (error instanceof AiServiceError) {
          sendJson(res, error.status, {
            error: error.message,
            code: error.code,
          });
          return;
        }
        sendJson(res, 500, {
          error: 'An unexpected server error occurred while analyzing the plant photo.',
          code: 'INTERNAL_ERROR',
        });
      }
      return;
    }

    if (req.method === 'POST' && urlPath === '/api/assistant') {
      try {
        const body = await readJsonBody(req, 512 * 1024);
        const language = body?.language === 'kn' ? 'kn' : 'en';
        const reply = await assistantFn({
          config,
          question: body?.question,
          history: body?.history,
          scanContext: body?.scanContext || null,
          language,
          knowledgeBase,
        });
        sendJson(res, 200, { reply });
      } catch (error) {
        if (error instanceof AiServiceError) {
          sendJson(res, error.status, {
            error: error.message,
            code: error.code,
          });
          return;
        }
        sendJson(res, 500, {
          error: 'An unexpected server error occurred while answering your question.',
          code: 'INTERNAL_ERROR',
        });
      }
      return;
    }

    if (urlPath.startsWith('/api/')) {
      sendJson(res, 404, { error: 'API endpoint not found.', code: 'NOT_FOUND' });
      return;
    }

    if (req.method === 'GET' || req.method === 'HEAD') {
      serveStaticFile(res, distDir, urlPath);
      return;
    }

    sendJson(res, 405, { error: 'Method not allowed.' });
  };
}

/**
 * Creates the Node HTTP server wrapping createRequestHandler.
 */
export function createAppServer(options = {}) {
  return http.createServer(createRequestHandler(options));
}

// Start server when executed directly
const isDirectRun =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isDirectRun) {
  loadDotEnv();
  const config = getServerConfig();
  const server = createAppServer({ config });
  server.listen(config.port, () => {
    console.log(
      `PlantCare AI server listening on http://localhost:${config.port} (provider=${config.provider}, configured=${config.isConfigured})`
    );
  });
}
