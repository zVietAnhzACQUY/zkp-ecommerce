import assert from 'node:assert/strict';
import {wtns} from 'snarkjs';
import {loyalty,business} from './inputs.mjs';
import {P} from '../packages/crypto-node/protocol.mjs';
let count=0;
async function check(id,input,valid){
 const file={type:'mem'};
 if(valid){await wtns.calculate(input,`artifacts/${id}/${id}_js/${id}.wasm`,file);assert(await wtns.check(`artifacts/${id}/${id}.r1cs`,file));}
 else await assert.rejects(wtns.calculate(input,`artifacts/${id}/${id}_js/${id}.wasm`,file));
 count++;
}
const L='loyalty_threshold_v1',B='business_operations_v1';
for(const [n,min,ok] of [['12000000','5000000',true],['3000000','5000000',false],['4999999','5000000',false],['5000000','5000000',true],['19999999','20000000',false],['20000000','20000000',true],['100000000000000','5000000',true],['100000000000001','5000000',false],[(1n<<48n).toString(),'5000000',false],[(P-1n).toString(),'5000000',false]])await check(L,await loyalty({spending:n,minimum_spending:min}),ok);
for(const overrides of [{s:'0'},{r_L:'0'},{spending:'-1',C_L:'1'},{C_L:'1'},{U:'1'},{minimum_spending:'100000000000001'}])await check(L,await loyalty(overrides),false);
for(const [v,ok] of [[{},true],[{d:'900'},false],[{t:'1000',c:'50',h:'900',d:'900'},false],[{t:'1000',c:'30',h:'960',d:'912'},true],[{t:'1000',c:'30',h:'960',d:'911'},false],[{t:'1000',c:'31',h:'960',d:'912'},false],[{h:'0',d:'0'},false],[{t:'0',c:'0',h:'0',d:'0'},false],[{d:'1001'},false],[{h:'1051'},false],[{c:'100'},false],[{t:'1',c:'0',h:'1',d:'1'},false],[{t:'1000000001'},false],[{t:'4294967296'},false],[{t:(P-1n).toString()},false],[{delivery_min_bps:'10001'},false],[{cancel_max_bps:'10001'},false],[{min_total:'1000000001'},false],[{r_M:'0'},false],[{r_G:'0'},false],[{s:'0'},false],[{C_M:'1'},false],[{C_G:'1'},false]])await check(B,await business(v),ok);
console.log(`Witness/R1CS constraints: ${count} positive/negative cases passed.`);process.exit(0);
