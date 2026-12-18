// Process-local experiment hook. No dist, product source or artifact is overwritten.
import fs from 'node:fs/promises';
import {syncBuiltinESMExports} from 'node:module';
import {resolve,basename} from 'node:path';
if(process.env.ZKP_ISOLATED_E2E!=='1'||!process.env.DATABASE_URL?.includes('zkp_test_run_'))throw Error('Isolated experiment required');
const read=fs.readFile;
const measured=await read(resolve('.local/experiments-v2-build/bundle/measured-worker.mjs'));
const root=resolve('apps');
fs.readFile=async function(path,...args){const name=String(path);if(name.startsWith(root)&&name.includes('dist')&&/^proof\.worker-.*\.js$/.test(basename(name)))return args[0]?measured.toString('utf8'):measured;return read.call(this,path,...args);};
syncBuiltinESMExports();
