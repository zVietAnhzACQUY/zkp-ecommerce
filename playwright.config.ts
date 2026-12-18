import {defineConfig} from '@playwright/test';
if(process.env.ZKP_ISOLATED_E2E!=='1')throw Error('Run npm run test:e2e to provision a separate test DB first.');
export default defineConfig({testDir:'tests/e2e',timeout:180000,workers:1,use:{baseURL:'http://localhost:5179',headless:true,actionTimeout:15000,viewport:{width:1440,height:1000},screenshot:'only-on-failure',trace:'off'},reporter:[['list'],['json',{outputFile:'test-results/e2e-results.json'}]]});
