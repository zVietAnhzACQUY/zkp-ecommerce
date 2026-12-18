import http from 'node:http';
import {readFile,stat} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
const target=new URL(process.env.API_TARGET??'http://127.0.0.1:8019');
if(target.hostname!=='127.0.0.1')throw Error('Only project loopback API target is allowed');
const ids=['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin'];
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.json':'application/json','.wasm':'application/wasm','.zkey':'application/octet-stream','.png':'image/png'};
const servers=[];
for(const [i,id] of ids.entries()){
 const port=5311+i,hostname='localhost',dist=path.resolve(root,'apps',id,'dist');
 const server=http.createServer(async(req,res)=>{
  res.setHeader('X-Content-Type-Options','nosniff');res.setHeader('Referrer-Policy','no-referrer');res.setHeader('Permissions-Policy','camera=(), microphone=(), geolocation=()');
  const allowedHosts=[hostname+':'+port,id+'.localhost:'+port];
  if(!allowedHosts.includes(req.headers.host)){res.writeHead(421);res.end('Unexpected application host');return;}
  if(req.url?.startsWith('/api/')){const headers={...req.headers,host:target.host,'x-zkp-app':id};delete headers['x-forwarded-host'];const upstream=http.request({hostname:target.hostname,port:target.port,method:req.method,path:req.url,headers},r=>{res.writeHead(r.statusCode??502,r.headers);r.pipe(res);});upstream.on('error',()=>{if(!res.headersSent)res.writeHead(503,{'Content-Type':'application/json'});res.end(JSON.stringify({detail:'NETWORK_UNAVAILABLE'}));});req.pipe(upstream);return;}
  if(!['GET','HEAD'].includes(req.method)){res.writeHead(405);res.end();return;}
  try{const pathname=decodeURIComponent(new URL(req.url,'http://'+hostname).pathname);let file=path.resolve(dist,'.'+pathname);if(file!==dist&&!file.startsWith(dist+path.sep)){res.writeHead(403);res.end();return;}let info;try{info=await stat(file);}catch{}if(!info?.isFile()){if(path.extname(pathname)){res.writeHead(404);res.end();return;}file=path.join(dist,'index.html');}const bytes=await readFile(file);res.setHeader('Content-Type',mime[path.extname(file)]??'application/octet-stream');res.setHeader('Cache-Control',file.endsWith('.html')?'no-store':'public, max-age=3600');res.setHeader('Content-Security-Policy',"default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'");res.writeHead(200);res.end(req.method==='HEAD'?undefined:bytes);}catch{res.writeHead(503);res.end('Build application before starting the proxy.');}
 });server.on('error',e=>{console.error(JSON.stringify({event:'APP_LISTEN_FAILED',app:id,code:e.code}));for(const s of servers)s.close();process.exitCode=1;});server.listen(port,'127.0.0.1',()=>console.log(JSON.stringify({event:'APP_READY',app:id,origin:`http://${hostname}:${port}`})));servers.push(server);
}
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>{for(const s of servers)s.close();});
