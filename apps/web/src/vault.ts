import {openDB} from 'idb';
import {utf8,type Vault} from './crypto';
const AAD=utf8('zkcommerce-vault/v1');
export type Sealed={version:1;kdf:'PBKDF2-SHA256';iterations:600000;salt:number[];iv:number[];ciphertext:number[]};
const db=()=>openDB('zkcommerce-vault-v1',1,{upgrade(db){db.createObjectStore('vaults');}});
async function key(passphrase:string,salt:Uint8Array,usage:KeyUsage[]){if(passphrase.length<12)throw Error('Dùng mật khẩu ví ít nhất 12 ký tự.');const base=await crypto.subtle.importKey('raw',utf8(passphrase),'PBKDF2',false,['deriveKey']);return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},base,{name:'AES-GCM',length:256},false,usage);}
export async function saveVault(user:string,vault:Vault,passphrase:string,createOnly=false){const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12));const ciphertext=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:AAD},await key(passphrase,salt,['encrypt']),utf8(JSON.stringify(vault)));const sealed:Sealed={version:1,kdf:'PBKDF2-SHA256',iterations:600000,salt:[...salt],iv:[...iv],ciphertext:[...new Uint8Array(ciphertext)]};const database=await db();
 if(createOnly)await database.add('vaults',sealed,user);
 else await database.put('vaults',sealed,user);
 return sealed;}
export async function hasVault(user:string){return Boolean(await(await db()).get('vaults',user));}
export async function loadVault(user:string,passphrase:string,sealed?:Sealed):Promise<Vault>{const v=sealed??await(await db()).get('vaults',user);if(!v||v.version!==1||v.kdf!=='PBKDF2-SHA256'||v.iterations!==600000||v.salt.length!==16||v.iv.length!==12||v.ciphertext.length>1000000)throw Error('Bản sao lưu ví không hợp lệ.');try{const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:new Uint8Array(v.iv),additionalData:AAD},await key(passphrase,new Uint8Array(v.salt),['decrypt']),new Uint8Array(v.ciphertext));const vault=JSON.parse(new TextDecoder().decode(raw));if(typeof vault.s!=='string'||typeof vault.U!=='string'||!Array.isArray(vault.bundles))throw Error();return vault;}catch{throw Error('Mật khẩu không đúng hoặc dữ liệu ví đã hỏng.');}}
export async function exportVault(user:string){return(await db()).get('vaults',user);}
