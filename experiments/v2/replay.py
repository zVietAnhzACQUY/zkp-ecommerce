"""Pure source-rule replay from exported synthetic evidence. No DB or keys."""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from apps.api.app import data_rules_v2 as rules
from experiments.v2.cases import qualifies
p=argparse.ArgumentParser();p.add_argument('folder');a=p.parse_args();folder=Path(a.folder)
expected={c['id']:c for c in json.loads((folder/'dataset.json').read_text(encoding='utf-8'))['cases']};results=[]
for path in sorted((folder/'inputs').glob('*-adapter.json')):
    v=json.loads(path.read_text(encoding='utf-8'));case=expected[v['case']]
    try:
        if v['scenario']=='loyalty':actual=rules.customer_snapshot(v['rows'],v['holder_id'],v['period_start'],v['period_end'],v['cutoff_at'])['values']
        else:
            snap=rules.business_snapshot(v['manifest'],v['order_rows'],v['logistics_rows']);actual={**snap['order_values'],**snap['logistics_values']}
        for k,value in case['expected_values'].items():assert actual[k]==value
        assert qualifies(v['scenario'],actual)==case['expected'];observed=case['expected']
    except ValueError as e:
        if not case.get('mismatch') or str(e)!='HANDOVER_SET_MISMATCH':raise
        observed=False
    results.append({'case':case['id'],'matched':True,'expected':case['expected'],'observed':observed})
assert len(results)==len(expected),'Source evidence incomplete'
(folder/'independent-replay.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print('Pure exported-source replay matched',len(results),'cases; no database/keys used.')
