"""One command: isolated sources, real UI, measurements, attacks, sanitized exports."""
import os,sys,json,time,secrets,subprocess,importlib.util,argparse,socket
import platform,importlib.metadata,hashlib
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT))
original_env=os.environ.copy()
p=argparse.ArgumentParser();p.add_argument('--serve',action='store_true',help='Keep only the isolated environment open for manual UI until Ctrl+C');p.add_argument('--isolation-check',action='store_true',help='Validate source setup / test servers / cleanup / original runtime restoration without benchmarking');p.add_argument('--cases',help='Comma-separated recipes for harness smoke; benchmark requires l-pass,b-pass');p.add_argument('--cold',type=int,default=5);p.add_argument('--warmups',type=int,default=2);p.add_argument('--runs',type=int,default=10);a=p.parse_args()
if min(a.cold,a.runs)<1 or a.warmups<0:p.error('Positive cold/runs and nonnegative warmups required')
run=time.strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3)
out=ROOT/'experiments/results'/run;out.mkdir(parents=True)
software={'python':sys.version,'os':platform.platform(),'packages':{name:importlib.metadata.version(name) for name in ['fastapi','psycopg','cryptography','sqlalchemy']}}
for name,args in [('git',['git','--version']),('node',['node','--version']),('npm',['npm.cmd','--version']),('docker',['docker','--version']),('compose',['docker','compose','version'])]:
    r=subprocess.run(args,capture_output=True,text=True,timeout=10);software[name]=r.stdout.strip() if r.returncode==0 else 'unavailable'
(out/'software.json').write_text(json.dumps(software,indent=2),encoding='utf-8')
tool_hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'experiments/v2').iterdir() if f.suffix in ('.py','.mjs')}
(out/'tool-manifest.json').write_text(json.dumps(tool_hashes,indent=2),encoding='utf-8')
os.environ['EXPERIMENT_OUTPUT']=str(out);os.environ['DEMO_PASSWORD']=secrets.token_urlsafe(24)
os.environ['EXPERIMENT_CANARY']='private-canary-'+secrets.token_hex(24)
os.environ['ZKP_ISOLATED_E2E']='1';os.environ['ZKP_V2_TEST']='1';os.environ['PLAYWRIGHT_BROWSERS_PATH']=str(ROOT/'.local/browsers')
os.environ['EXPERIMENT_COLD']=str(a.cold);os.environ['EXPERIMENT_WARMUPS']=str(a.warmups);os.environ['EXPERIMENT_RUNS']=str(a.runs)
spec=importlib.util.spec_from_file_location('isolated_setup',ROOT/'tests/conftest.py');setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)
processes=[];logs=[];prepared=False;was_running=(ROOT/'.local/server-pids.json').exists();restored=False;status='failed';stage='preflight'
def command(args,**kw):
    r=subprocess.run(args,cwd=ROOT,**kw)
    if r.returncode:raise RuntimeError('Failed stage: '+stage)
def own_script(name):command(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts'/name)],env=original_env)
def check_original_runtime():
    import http.client
    deadline=time.monotonic()+30
    while True:
        try:
            for port,name in [(8019,None),*[(5311+i,n) for i,n in enumerate(['abc-shop','abc-business','partner-store','customer-wallet','order-data-issuer','logistics-issuer','business-partner','platform-admin'])]]:
                c=http.client.HTTPConnection('127.0.0.1',port,timeout=2);c.request('GET','/api/health',headers={} if name is None else {'Host':f'localhost:{port}'})
                r=c.getresponse();assert r.status==200 and json.loads(r.read())['status']=='ok';c.close()
            return
        except (OSError,AssertionError,ValueError):
            if time.monotonic()>deadline:raise RuntimeError('Original runtime did not become healthy after restoration')
            time.sleep(.25)
def launch(args,label):
    file=(Path(os.environ['LOG_DIRECTORY']).parent/(label+'-server.log'));file.parent.mkdir(parents=True,exist_ok=True)
    f=file.open('w',encoding='utf-8');logs.append(f)
    child=subprocess.Popen(args,cwd=ROOT,env=os.environ,stdout=f,stderr=f,creationflags=subprocess.CREATE_NO_WINDOW);processes.append(child)
try:
    if was_running:own_script('stop.ps1')
    stage='isolated database and keys';setup.pytest_configure(SimpleNamespace(args=['experiments']));prepared=True
    private=Path(os.environ['KEY_DIRECTORY']).parent
    (private/'access.env').write_text('DEMO_PASSWORD='+os.environ['DEMO_PASSWORD']+'\n',encoding='utf-8')
    stage='v2 activation';command([sys.executable,'scripts/configure_v2.py','--enable'])
    stage='source preparation'
    from experiments.v2.prepare import prepare
    prepare(out,a.cases.split(',') if a.cases else None)
    stage='exported-source independent replay';command([sys.executable,'experiments/v2/replay.py',str(out)])
    stage='instrumented worker build';command(['node','experiments/v2/build-worker.mjs'])
    os.environ['API_TARGET']='http://127.0.0.1:8029'
    stage='isolated servers'
    launch([sys.executable,'-m','uvicorn','experiments.v2.api_probe:app','--host','127.0.0.1','--port','8029','--no-access-log'],'api')
    launch(['node','--import','./experiments/v2/server-hook.mjs','scripts/serve-ecosystem.mjs'],'ecosystem')
    import urllib.request
    deadline=time.monotonic()+45
    while True:
        if any(c.poll() is not None for c in processes):raise RuntimeError('Own experiment server stopped; private logs only')
        try:
            with urllib.request.urlopen('http://127.0.0.1:8029/api/health',timeout=2) as r:assert r.status==200
            with socket.create_connection(('127.0.0.1',5314),timeout=2):pass
            break
        except OSError:
            if time.monotonic()>deadline:raise
            time.sleep(.25)
    if a.serve:
        print('Isolated UI ready. Dataset: '+str(out/'dataset.json')+'; password only in '+str(private/'access.env')+'. Ctrl+C to clean up and restore existing servers.',flush=True)
        while True:time.sleep(1)
    if a.isolation_check:stage='isolation lifecycle check'
    else:
        stage='browser data matrix and benchmarks';command(['node','experiments/v2/browser.mjs'])
        stage='adversarial verification';command([sys.executable,'experiments/v2/attacks.py'])
        stage='verification key component check';command(['node','experiments/v2/verification-key-check.mjs',str(out)])
        stage='privacy collector controls';command(['node','experiments/v2/privacy-selfcheck.mjs',str(out)])
        stage='summary';command(['node','experiments/v2/summarize.mjs'])
    status='complete'
except KeyboardInterrupt:
    status='manual-environment-closed' if a.serve else 'interrupted'
finally:
    for child in reversed(processes):
        if child.poll() is None:subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for child in processes:
        try:child.wait(timeout=10)
        except subprocess.TimeoutExpired:status='cleanup-failed'
    for f in logs:f.close()
    if prepared:
        # Scan private logs for canaries without exporting raw log content.
        from experiments.v2.privacy import scan_logs
        log_report=scan_logs(out,Path(os.environ['LOG_DIRECTORY']))
        if any(f['canary_hits'] or f['forbidden_json_keys'] for f in log_report['files']):status='privacy-check-failed'
        setup.pytest_sessionfinish(None,0)
    time.sleep(1)
    if was_running:
        own_script('start.ps1');check_original_runtime();restored=True
    changed=[f for f,h in tool_hashes.items() if hashlib.sha256((ROOT/f).read_bytes()).hexdigest()!=h]
    (out/'run-status.json').write_text(json.dumps({'status':status,'last_stage':stage,'isolated_database_removed':prepared,'existing_servers_restored':restored,'restoration_health_checked':restored,'tool_files_changed_during_run':changed},indent=2),encoding='utf-8')
    print('Experiment report: '+str(out),flush=True)
if status not in ('complete','manual-environment-closed'):sys.exit(1)
