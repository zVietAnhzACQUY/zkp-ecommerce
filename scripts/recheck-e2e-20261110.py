"""Five fresh-DB UI runs of the existing unmodified product build.
Only the audit copy of the test gains stage records and a Holder decision check.
Never runs migrations, seed, or activation against the demonstration database.
"""
import os,sys,json,time,subprocess,importlib.util,http.client
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];os.chdir(ROOT)
OUT=ROOT/'.local/recheck-20261110/e2e';OUT.mkdir(parents=True,exist_ok=True)
original_env=os.environ.copy()
source=(ROOT/'tests/e2e/v2.spec.ts').read_text(encoding='utf-8')
source=source.replace("'v2-buyer-'","'recheck-20261110-buyer-'")
source=source.replace("'test-results/ecosystem-acceptance.jsonl'","process.env.RECHECK_OUTPUT+'/timings.jsonl'")
source=source.replace("'test-results/ecosystem'","process.env.RECHECK_OUTPUT!")
source=source.replace("'.local/design-refresh/","process.env.RECHECK_OUTPUT+'/")
source=source.replace("'test-results/ecosystem/","process.env.RECHECK_OUTPUT+'/")
source=source.replace("await productCopy(partner);await capture(partner,'", "await productCopy(partner);await capture(partner,'")
source=source.replace("for(const p of [business,marketplace,logistics,partner])", "await business.getByRole('button',{name:'Cập nhật hồ sơ',exact:true}).click();await expect(business.locator('.decision-note')).toContainText('Đồng ý hợp tác sau khi xem hồ sơ và chứng minh.');await capture(business,process.env.RECHECK_OUTPUT+'/business-holder-decision.png');for(const p of [business,marketplace,logistics,partner])")
source=source.replace("function watchVerifier(context:import('@playwright/test').BrowserContext){", """function watchVerifier(context:import('@playwright/test').BrowserContext){
 context.on('page', page=>page.on('worker', worker=>appendFileSync(process.env.RECHECK_OUTPUT+'/stages.jsonl',JSON.stringify({at:new Date().toISOString(),stage:'browser-worker-created',origin:new URL(page.url()).origin,worker_path:new URL(worker.url()).pathname})+'\\n')));
 context.on('response', async response=>{try{const r=response.request(),path=new URL(r.url()).pathname;if(r.method()!=='POST'||!/^\\/api\\/(issuances|presentations|commerce\\/orders|business\\/cases|business\\/cohorts)/.test(path))return;const body=await response.json();const publicPayload=path==='/api/presentations'?r.postDataJSON():null;appendFileSync(process.env.RECHECK_OUTPUT+'/stages.jsonl',JSON.stringify({at:new Date().toISOString(),path,status:response.status(),id:body.id,request_id:body.request_id,attestation_id:body.attestation_id,state:body.state,outcome:body.outcome,reason:body.reason_code,benefit_applied:body.benefit_applied,circuit:publicPayload?.circuit_id,public_signal_count:publicPayload?.public_signals?.length,presentation_top_keys:publicPayload?Object.keys(publicPayload):undefined})+'\\n');}catch{}});
""")
(OUT/'v2.spec.ts').write_text(source,encoding='utf-8')
(OUT/'playwright.config.ts').write_text("""import {defineConfig} from '@playwright/test';
if(process.env.ZKP_ISOLATED_E2E!=='1')throw Error('Dedicated test DB required');
export default defineConfig({testDir:'.',testMatch:'v2.spec.ts',workers:1,retries:0,outputDir:process.env.RECHECK_OUTPUT+'/test-output',use:{headless:true,actionTimeout:15000,viewport:{width:1440,height:1000},screenshot:'only-on-failure',trace:'off'},reporter:[['list'],['json',{outputFile:process.env.RECHECK_OUTPUT+'/results.json'}]]});
""",encoding='utf-8')
def own_script(name):
    subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts'/name)],env=original_env,check=True)
def healthy(port):
    try:
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=2);c.request('GET','/api/health');r=c.getresponse();ok=r.status==200 and json.loads(r.read())['status']=='ok';c.close();return ok
    except (OSError,ValueError):return False
was_running=(ROOT/'.local/server-pids.json').exists();records=[]
try:
    if was_running:own_script('stop.ps1')
    for index in range(1,6):
        os.environ.clear();os.environ.update(original_env)
        folder=OUT/f'run-{index}';folder.mkdir(exist_ok=True)
        spec=importlib.util.spec_from_file_location(f'audit_setup_{index}',ROOT/'tests/conftest.py');setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)
        children=[];logs=[];prepared=False;record={'run':index,'started_at':time.strftime('%Y-%m-%dT%H:%M:%S%z'),'database':None,'test_exit':None}
        try:
            setup.pytest_configure(SimpleNamespace(args=['audit-e2e']));prepared=True;record['database']=setup._database
            subprocess.run([sys.executable,'scripts/configure_v2.py','--enable'],check=True)
            os.environ.update(API_TARGET='http://127.0.0.1:8029',ZKP_ISOLATED_E2E='1',ZKP_V2_TEST='1',ZKP_BROWSER_RUN_ID=setup._database,PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.local/browsers'),RECHECK_OUTPUT=str(folder))
            for label,args in [('api',[sys.executable,'-m','uvicorn','apps.api.app.main:app','--host','127.0.0.1','--port','8029','--no-access-log']),('ecosystem',['node','scripts/serve-ecosystem.mjs'])]:
                log=(folder/(label+'.log')).open('w',encoding='utf-8');logs.append(log);children.append(subprocess.Popen(args,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW))
            deadline=time.monotonic()+45
            while not healthy(8029):
                if time.monotonic()>deadline or any(p.poll() is not None for p in children):raise RuntimeError('Audit server not healthy')
                time.sleep(.2)
            with (folder/'test.log').open('w',encoding='utf-8') as log:
                r=subprocess.run(['node','node_modules/@playwright/test/cli.js','test','--config',str(OUT/'playwright.config.ts')],stdout=log,stderr=log)
            record['test_exit']=r.returncode
        except Exception as e:record['error']=type(e).__name__+': '+str(e)[:150]
        finally:
            for child in reversed(children):
                if child.poll() is None:subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for child in children:child.wait(timeout=15)
            for log in logs:log.close()
            if prepared:setup.pytest_sessionfinish(None,0)
            record['finished_at']=time.strftime('%Y-%m-%dT%H:%M:%S%z');records.append(record)
            (OUT/'runs.json').write_text(json.dumps(records,indent=2),encoding='utf-8');print(json.dumps(record),flush=True)
            time.sleep(1)
        if record['test_exit']!=0:break
finally:
    os.environ.clear();os.environ.update(original_env)
    if was_running:
        own_script('start.ps1');deadline=time.monotonic()+30
        while not healthy(8019) and time.monotonic()<deadline:time.sleep(.2)
        print('Original API health restored:',healthy(8019),flush=True)
if len(records)!=5 or any(r['test_exit']!=0 for r in records):sys.exit(1)
