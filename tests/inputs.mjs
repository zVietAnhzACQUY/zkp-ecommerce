import {readFile} from 'node:fs/promises';
import {pose,domains} from '../packages/crypto-node/protocol.mjs';
export const golden=JSON.parse(await readFile('fixtures/golden.json'));
export async function loyalty(overrides={}){
 const x={s:golden.s,U:golden.U,spending:'12000000',r_L:'123',m_L:golden.canonical.m,minimum_spending:'5000000',q:golden.q,...overrides};
 x.C_L=overrides.C_L??await pose([domains['loyalty/v1'],x.U,x.spending,x.r_L,x.m_L]);return x;
}
export async function business(overrides={}){
 const x={s:golden.s,U:golden.U,t:'1050',c:'21',h:'1000',d:'965',r_M:'456',r_G:'789',m_M:golden.canonical.m,m_G:golden.canonical.m,delivery_min_bps:'9500',cancel_max_bps:'300',min_total:'100',min_shipped:'100',q:golden.q,...overrides};
 // Let negative numeric tests enter WASM directly; commitments may use p-1 but not negatives.
 x.C_M=overrides.C_M??await pose([domains['marketplace/v1'],x.U,x.t,x.c,x.r_M,x.m_M]);
 x.C_G=overrides.C_G??await pose([domains['logistics/v1'],x.U,x.h,x.d,x.r_G,x.m_G]);return x;
}
