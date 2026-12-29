'use strict';

export const DEFAULT_API = 'https://spine-psd-converter.spine-animator-f8692224.workers.dev';
const MAX_BYTES = 90 * 1024 * 1024;

async function json(response) {
  let body = {};
  try { body = await response.json(); } catch {}
  if (!response.ok) {
    const error = body?.error;
    throw new Error(error?.message || error?.code || 'PSD_SERVICE_HTTP_' + response.status);
  }
  return body;
}

export async function convertPsd(file, {
  api = DEFAULT_API,
  fetchImpl = fetch,
  onProgress = () => {},
  pollInterval = 4000,
  timeout = 30 * 60 * 1000,
  sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
} = {}) {
  if (!file || !/\.(psd|psb)$/i.test(file.name || '')) throw new Error('Выберите файл PSD или PSB.');
  if (!Number.isSafeInteger(file.size) || file.size < 26) throw new Error('Файл пуст или повреждён.');
  if (file.size > MAX_BYTES) throw new Error('Максимальный размер PSD/PSB — 90 MiB.');
  const base = api.replace(/\/$/, '');
  const upload = await json(await fetchImpl(base + '/api/uploads', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ fileName: file.name, size: file.size })
  }));
  const parts = [];
  for (let index = 0; index < upload.partCount; index++) {
    const start = index * upload.chunkSize;
    const chunk = file.slice(start, Math.min(file.size, start + upload.chunkSize));
    const response = await fetchImpl(base + '/api/uploads/' + upload.uploadId + '/' + index, {
      method: 'PUT', headers: { 'content-type': 'application/octet-stream' }, body: chunk
    });
    if (!response.ok) await json(response);
    parts.push(index);
    onProgress({ phase: 'uploading', uploaded: Math.min(file.size, start + chunk.size), total: file.size });
  }
  const queued = await json(await fetchImpl(base + '/api/uploads/' + upload.uploadId + '/complete', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ uploadedParts: parts })
  }));
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    await sleep(Math.max(1000, Math.min(pollInterval, Number(queued.pollAfterMs) || pollInterval)));
    const status = await json(await fetchImpl(base + '/api/jobs/' + queued.jobId));
    onProgress({ phase: status.status, jobId: queued.jobId, status });
    if (status.status === 'failed') throw new Error(status.error?.message || status.error?.code || 'PSD_CONVERSION_FAILED');
    if (status.status === 'succeeded') {
      const result = await fetchImpl(base + '/api/jobs/' + queued.jobId + '/download');
      if (!result.ok) await json(result);
      return { blob: await result.blob(), jobId: queued.jobId, status };
    }
  }
  throw new Error('PSD_JOB_TIMEOUT: задача продолжает обрабатываться; повторно загружать файл не нужно.');
}
