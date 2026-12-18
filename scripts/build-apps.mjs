import {spawnSync} from 'node:child_process';
const ids=['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin'];
const check=spawnSync(process.execPath,['node_modules/typescript/bin/tsc','--noEmit','-p','apps'],{stdio:'inherit'});if(check.status)process.exit(check.status??1);
for(const id of ids){const build=spawnSync(process.execPath,['node_modules/vite/bin/vite.js','build','--config',`apps/${id}/vite.config.ts`],{stdio:'inherit'});if(build.status)process.exit(build.status??1);}
