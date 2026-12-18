// Positive control for the evidence collector, not a statement about all traffic.
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {auditor} from './privacy.mjs';
const secret=randomBytes(32).toString('hex'),a=auditor();a.remember({s:secret,bundles:[]});
a.inspect({renamed:{unrelated_name:secret}},'renamed-literal-positive');
a.inspect({renamed:[{unrelated_name:Buffer.from(secret).toString('base64')}]},'nested-base64-positive');
a.inspect({minimum_completed_orders:10,eligible:true},'safe-public-negative');
const result=await a.finish(),literal=result.violations.some(v=>v.label==='renamed-literal-positive'&&v.kind==='private-value-or-encoding'),encoded=result.violations.some(v=>v.label==='nested-base64-positive'&&v.kind==='private-value-or-encoding'),safe=!result.violations.some(v=>v.label==='safe-public-negative');assert(literal&&encoded&&safe);
await writeFile(resolve(process.argv[2],'privacy-positive-controls.json'),JSON.stringify({scope:'Collector unit positive/negative controls, no application requests. No generated secret saved.',renamed_value_detected:literal,nested_base64_detected:encoded,safe_public_threshold_not_flagged:safe,passed:true},null,2));console.log('Privacy collector detects private values under renamed nested fields and base64; public threshold control stays unflagged.');
