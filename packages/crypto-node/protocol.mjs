import canonicalize from 'canonicalize';
import {createHash, randomBytes} from 'node:crypto';
import {buildPoseidon} from '../../node_modules/circomlibjs/src/poseidon_wasm.js';
export const P=21888242871839275222246405745257275088548364400416034343698204186575808495617n;
export const jcs=canonicalize;
export const hash=(v)=>createHash('sha256').update(v).digest('hex');
export const hf=(label,value)=>(BigInt('0x'+hash(Buffer.concat([Buffer.from(label+'\0'),Buffer.from(jcs(value))])))%P).toString();
export const labels=['holder/v1','loyalty/v1','marketplace/v1','logistics/v1','presentation/v1'];
export const domains=Object.fromEntries(labels.map(x=>[x,hf('domain/v1',x)]));
export const field=(x)=>{if(typeof x!=='string'|| !/^(0|[1-9][0-9]*)$/.test(x)||BigInt(x)>=P)throw Error('INVALID_FIELD');return x;};
export const randomField=()=>{for(;;){const n=BigInt('0x'+randomBytes(32).toString('hex'));if(n>0n&&n<P)return n.toString();}};
let poseidon;
export async function pose(values){poseidon??=await buildPoseidon();return poseidon.F.toString(poseidon(values.map(x=>BigInt(field(String(x))))));}
export const orders={loyalty_threshold_v1:['B','U','C_L','m_L','minimum_spending','q'],business_operations_v1:['B','U','C_M','C_G','m_M','m_G','delivery_min_bps','cancel_max_bps','min_total','min_shipped','q']};
