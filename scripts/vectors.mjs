import {mkdir,writeFile} from 'node:fs/promises';
import {domains,hf,jcs,pose,orders} from '../packages/crypto-node/protocol.mjs';
const s='123456789', q=hf('verification-request/v1',{nonce:'test',policy:'gold',null:null});
const U=await pose([domains['holder/v1'],s]);
const metadata={a:'Tiếng Việt',b:null,z:'100000000000000'};
const m=hf('metadata/v1',metadata);
const v={profile:'golden-test-only/v1',domains,canonical:{value:metadata,utf8:jcs(metadata),m},s,U,q,
loyalty:{spending:'12000000',r_L:'123',m_L:m,C_L:await pose([domains['loyalty/v1'],U,'12000000','123',m])},
marketplace:{t:'1050',c:'21',r_M:'456',m_M:m,C_M:await pose([domains['marketplace/v1'],U,'1050','21','456',m])},
logistics:{h:'1000',d:'965',r_G:'789',m_G:m,C_G:await pose([domains['logistics/v1'],U,'1000','965','789',m])},B:await pose([domains['presentation/v1'],s,q]),public_signal_order:orders};
await mkdir('fixtures',{recursive:true});await mkdir('circuits/lib',{recursive:true});
await writeFile('fixtures/golden.json',JSON.stringify(v,null,2)+'\n');
await writeFile('circuits/lib/domains.circom','pragma circom 2.2.2;\n'+Object.entries(domains).map(([k,v])=>`function D_${k.split('/')[0]}() { return ${v}; }`).join('\n')+'\n');
console.log('Golden vectors and circuit domains generated (public test secrets only).');
process.exit(0);
