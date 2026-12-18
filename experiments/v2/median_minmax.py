"""Summarize a completed run without modifying its evidence files."""
import csv, json, math, statistics, sys
from pathlib import Path

def main(folder):
    folder = Path(folder)
    status = json.loads((folder / 'run-status.json').read_text(encoding='utf-8'))
    if status.get('status') != 'complete':
        raise ValueError('Lượt chạy chưa có trạng thái complete')
    with (folder / 'browser-samples.csv').open(encoding='utf-8-sig', newline='') as f:
        samples = list(csv.DictReader(f))
    fields = ('witness_ms','groth16_prove_ms','claim_to_acceptance_ms',
              'backend_crypto_rpc_ms','proof_json_bytes','public_signals_json_bytes',
              'presentation_json_bytes')
    required = {'scenario','cache','warmup','status',*fields}
    if samples and not required.issubset(samples[0]):
        raise ValueError('CSV thiếu cột: '+', '.join(sorted(required-set(samples[0]))))
    result=[]
    for scenario in ('loyalty','business'):
        for cache in ('cold','warm'):
            group=[r for r in samples if r['scenario']==scenario and r['cache']==cache]
            flag=lambda r: r['warmup'].strip().lower() in ('true','1')
            measured=[r for r in group if not flag(r)]
            good=[r for r in measured if r['status']=='ok']
            result.append({'scenario':scenario,'cache':cache,'warmup':sum(map(flag,group)),
                'attempts':len(measured),'success':len(good),'errors':len(measured)-len(good)})
            for field in fields:
                vals=[]
                for r in good:
                    try: v=float(r[field])
                    except (TypeError,ValueError): continue
                    if math.isfinite(v): vals.append(v)
                result.append({'scenario':scenario,'cache':cache,'metric':field,'n':len(vals),
                    'median':statistics.median(vals) if vals else None,
                    'min':min(vals) if vals else None,'max':max(vals) if vals else None,
                    'missing_from_success':len(good)-len(vals)})
    return result

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Dùng: python median_minmax.py <thu_muc_luot_chay>')
    print(json.dumps(main(sys.argv[1]),ensure_ascii=False,indent=2,allow_nan=False))
