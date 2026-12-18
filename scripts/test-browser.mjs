import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const python=fileURLToPath(new URL('../.venv/Scripts/python.exe',import.meta.url));
const r=spawnSync(python,['scripts/test_browser_isolated.py',...process.argv.slice(2)],{stdio:'inherit'});
process.exit(r.status??1);
