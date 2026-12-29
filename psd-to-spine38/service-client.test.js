import test from 'node:test';
import assert from 'node:assert/strict';
import { convertPsd } from './service-client.js';

test('rejects unsupported files before network access', async () => {
  await assert.rejects(() => convertPsd({ name: 'art.png', size: 100 }), /PSD или PSB/);
});

test('uploads chunks, polls the job and returns the ZIP', async () => {
  const calls = [];
  const zip = new Blob(['zip']);
  const fetchImpl = async (url, options = {}) => {
    calls.push([url, options.method || 'GET']);
    if (url.endsWith('/api/uploads')) return Response.json({ uploadId: 'a'.repeat(32), chunkSize: 3, partCount: 2 });
    if (/\/api\/uploads\/[a-f0-9]+\/\d+$/.test(url)) return new Response(null, { status: 204 });
    if (url.endsWith('/complete')) return Response.json({ jobId: 'b'.repeat(32), pollAfterMs: 1000 });
    if (/\/api\/jobs\/b{32}$/.test(url)) return Response.json({ status: 'succeeded', result: { fileName: 'psd2spine-source.zip' } });
    if (url.endsWith('/download')) return new Response(zip);
    throw new Error('Unexpected request ' + url);
  };
  const file = new Blob(['abcdefghijklmnopqrstuvwxyz']);
  file.name = 'character.psd';
  const result = await convertPsd(file, { fetchImpl, sleep: async () => {}, pollInterval: 1000 });
  assert.equal(result.jobId, 'b'.repeat(32));
  assert.equal(await result.blob.text(), 'zip');
  assert.equal(calls.filter(([, method]) => method === 'PUT').length, 2);
});
