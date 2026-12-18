"""Run real browser journeys against an ephemeral database, then restore own demo servers."""
import os,sys,subprocess,importlib.util,time,urllib.request,socket
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
original_env=os.environ.copy()
spec=importlib.util.spec_from_file_location('zkp_test_setup',ROOT/'tests/conftest.py');setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)
processes=[];logs=[];was_running=(ROOT/'.local/server-pids.json').exists();restore=was_running and os.environ.get('ZKP_NO_RESTORE')!='1';prepared=False
def powershell(script):
    r=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts'/script)],cwd=ROOT)
    if r.returncode:raise RuntimeError('Project server script failed: '+script)
def launch(args,label,env):
    log=(ROOT/'.local'/(label+'-test.log')).open('w',encoding='utf-8');logs.append(log)
    p=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW);processes.append(p)
    return p
try:
    if was_running:powershell('stop.ps1')
    setup.pytest_configure(SimpleNamespace(args=['tests/e2e']));prepared=True
    if os.environ.get('ZKP_V2_TEST')=='1':
        subprocess.run([str(ROOT/'.venv/Scripts/python.exe'),'scripts/configure_v2.py','--enable'],cwd=ROOT,check=True)
    env=os.environ.copy();env['API_TARGET']='http://127.0.0.1:8029';env['ZKP_ISOLATED_E2E']='1';env['ZKP_BROWSER_RUN_ID']=setup._database;env['PLAYWRIGHT_BROWSERS_PATH']=str(ROOT/'.local/browsers')
    launch([str(ROOT/'.venv/Scripts/python.exe'),'-m','uvicorn','apps.api.app.main:app','--host','127.0.0.1','--port','8029','--no-access-log'],'api',env)
    launch(['node','node_modules/vite/bin/vite.js','preview','--config','apps/web/vite.config.ts'],'legacy',env)
    launch(['node','scripts/serve-ecosystem.mjs'],'ecosystem',env)
    deadline=time.monotonic()+45
    while True:
        if any(p.poll() is not None for p in processes):raise RuntimeError('Test server stopped; inspect .local/*-test.log')
        try:
            with urllib.request.urlopen('http://127.0.0.1:8029/api/health',timeout=2) as r:assert r.status==200
            with urllib.request.urlopen('http://localhost:5179',timeout=2) as r:assert r.status==200
            break
        except Exception:
            if time.monotonic()>deadline:raise RuntimeError('Isolated test servers did not become healthy')
            time.sleep(.25)
    r=subprocess.run(['node','node_modules/@playwright/test/cli.js','test',*sys.argv[1:]],cwd=ROOT,env=env)
    result=r.returncode
finally:
    for p in reversed(processes):
        if p.poll() is None:subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for p in processes:
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:raise RuntimeError('Own test process did not stop')
    for f in logs:f.close()
    deadline=time.monotonic()+20
    while any(socket.socket().connect_ex(('127.0.0.1',port))==0 for port in [5179,8029,*range(5311,5319)]):
        if time.monotonic()>deadline:raise RuntimeError('Own test port did not close before restart')
        time.sleep(.25)
    time.sleep(1)
    if prepared:setup.pytest_sessionfinish(None,0)
    os.environ.clear()
    os.environ.update(original_env)
    if restore:powershell('start.ps1')
sys.exit(result)
