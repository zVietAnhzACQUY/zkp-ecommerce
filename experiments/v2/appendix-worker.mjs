// Worker thử nghiệm dùng đúng mã ví hiện tại và hiện vật đã ghim.
import http from 'node:http';
import path from 'node:path';
import { readFile, mkdir } from 'node:fs/promises';
import { build } from 'vite';

const root = process.cwd();
const scratch = path.resolve(process.argv[2]);
if (!scratch.startsWith(path.join(root, '.local', 'appendix-abc') + path.sep)) {
  throw Error('Invalid experiment scratch directory');
}
process.env.PLAYWRIGHT_BROWSERS_PATH ??= path.resolve('.local/browsers');
const { chromium } = await import('@playwright/test');
let raw = '';
for await (const chunk of process.stdin) raw += chunk;
const { vault, claimed, policies, phase } = JSON.parse(raw);
if (phase !== 'baseline' && phase !== 'approved') throw Error('Invalid experiment phase');

const product = path.resolve('apps/web/src/proof.worker.ts');
const original = await readFile(product, 'utf8');
const policyBoundary = "\n if(!allowed[R.policy_id]";
if (original.split(policyBoundary).length !== 2) throw Error('Wallet policy boundary changed');
const source = Object.keys(policies).length
  ? original.replace(policyBoundary, '\n Object.assign(allowed, ' + JSON.stringify(policies) + ');' + policyBoundary)
  : original;
const bundleDir = path.join(scratch, phase);
await mkdir(bundleDir, { recursive: true });
const result = await build({
  configFile: false,
  logLevel: 'error',
  resolve: { alias: { '@zk/poseidon': path.resolve('node_modules/circomlibjs/src/poseidon_wasm.js') } },
  plugins: [{
    name: 'experiment-wallet',
    load(id) {
      if (id === product.replaceAll('\\', '/')) return source;
    },
  }],
  build: {
    target: 'es2022', outDir: bundleDir, emptyOutDir: false,
    lib: { entry: product, formats: ['es'], fileName: () => 'worker.mjs' },
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
});
const emitted = result.output ?? result[0]?.output;
if (!emitted?.some(file => file.fileName === 'worker.mjs')) throw Error('Worker build missing');
const circuit = 'loyalty_combined_v2';
const dir = path.join(root, 'artifacts', circuit);
const manifest = await readFile(path.join(dir, 'manifest.json'));
const assets = {
  [`/artifacts/${circuit}/manifest.json`]: ['application/json', manifest],
  [`/artifacts/${circuit}/${circuit}.wasm`]: ['application/wasm', await readFile(path.join(dir, `${circuit}_js`, `${circuit}.wasm`))],
  [`/artifacts/${circuit}/${circuit}.zkey`]: ['application/octet-stream', await readFile(path.join(dir, `${circuit}.zkey`))],
  '/worker.mjs': ['text/javascript', await readFile(path.join(bundleDir, 'worker.mjs'))],
};
const server = http.createServer((req, res) => {
  if (req.url === '/') {
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end('<!doctype html><title>ZKP experiment</title>');
    return;
  }
  const asset = assets[req.url];
  if (!asset) {
    res.writeHead(404).end();
    return;
  }
  res.writeHead(200, { 'Content-Type': asset[0] }).end(asset[1]);
});
let browser;
try {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(`http://127.0.0.1:${server.address().port}/`);
  const answer = await page.evaluate(data => new Promise((resolve, reject) => {
    const worker = new Worker('/worker.mjs', { type: 'module' });
    const timeout = setTimeout(() => reject(Error('Worker timeout')), 120000);
    worker.onmessage = event => {
      clearTimeout(timeout);
      worker.terminate();
      resolve(event.data);
    };
    worker.onerror = () => {
      clearTimeout(timeout);
      worker.terminate();
      reject(Error('Browser Worker failed'));
    };
    worker.postMessage({ op: 'prove', value: data });
  }), { vault, ...claimed });
  process.stdout.write(JSON.stringify({ answer, chromium: browser.version() }));
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
