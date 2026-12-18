"""Export counts/schema only; never copy raw server logs into evidence."""
import os,json,base64,urllib.parse,hashlib
from pathlib import Path
FORBIDDEN={'opening','witness','wallet_secret','s','r_l','r_m','r_g','private_bundle','password','cookie','authorization'}
def scan_logs(folder,logdir):
    canary=os.environ.get('EXPERIMENT_CANARY','')
    needles=[x for x in (canary,urllib.parse.quote(canary),base64.b64encode(canary.encode()).decode()) if x]
    files=list(logdir.rglob('*')) if logdir.exists() else []
    files += list(logdir.parent.glob('*-server.log'))
    report=[]
    def bad_keys(v):
        if isinstance(v,dict):return sum((k.lower() in FORBIDDEN)+bad_keys(x) for k,x in v.items())
        if isinstance(v,list):return sum(map(bad_keys,v))
        return 0
    for p in files:
        if not p.is_file():continue
        raw=p.read_text(encoding='utf-8',errors='replace');keys=0
        for line in raw.splitlines():
            try:keys+=bad_keys(json.loads(line))
            except (ValueError,TypeError):pass
        report.append({'file_sha256':hashlib.sha256(p.name.encode()).hexdigest(),'bytes':p.stat().st_size,'canary_hits':sum(raw.count(n) for n in set(needles)),'forbidden_json_keys':keys})
    result={'scope':'All files in the isolated LOG_DIRECTORY and own API/proxy stdout/stderr. High-entropy canary literal/URL/base64 search and recursive structured-field inspection. No raw log export; absence is bounded to this run, not OS/network infrastructure.', 'files':report}
    Path(folder,'log-inspection.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result
