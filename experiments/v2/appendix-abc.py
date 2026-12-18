"""A: đối chiếu lượt đo đã lưu. C và B: API và Worker thật trên PostgreSQL riêng."""
import csv
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
JST = datetime.now().astimezone()
RUN = 'appendix-abc-' + JST.strftime('%Y%m%d-%H%M%S') + '-' + secrets.token_hex(3)
OUT = ROOT / 'experiments/results' / RUN
OUT.mkdir()
TEMP = ROOT / '.local/appendix-abc' / RUN
TEMP.mkdir(parents=True)
BASELINE = '20261213-120041-c88206'
OLD = OUT.parent / BASELINE
PG = Path(os.environ.get('ZKP_APPENDIX_PG_BIN', 'C:/Program Files/PostgreSQL/18/bin'))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def tabulate(name, rows):
    with (OUT / name).open('x', newline='', encoding='utf-8-sig') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def execute(args, **kwargs):
    proc = subprocess.run([str(a) for a in args], capture_output=True, encoding='utf-8',
                          errors='replace', timeout=180, creationflags=subprocess.CREATE_NO_WINDOW, **kwargs)
    if proc.returncode:
        # Logs from the disposable cluster stay local. Do not export paths, credentials or SQL text.
        with (TEMP / 'diagnostic.txt').open('a', encoding='utf-8') as f:
            f.write(f'{Path(args[0]).name} ({proc.returncode})\n{proc.stdout}\n{proc.stderr}\n')
        raise RuntimeError(f'{Path(args[0]).name} failed ({proc.returncode})')
    return proc.stdout


def classify_a():
    files = ['comparison-loyalty.json', 'comparison-business.json', 'comparison-samples.csv',
             'privacy-observation.json', 'privacy-positive-controls.json']
    privacy = json.loads((OLD / files[3]).read_text(encoding='utf-8'))
    controls = json.loads((OLD / files[4]).read_text(encoding='utf-8'))
    assert controls['passed'] and not privacy['violations']
    with (OLD / files[2]).open(encoding='utf-8-sig', newline='') as fp:
        samples = list(csv.DictReader(fp))
    rows = []
    for scenario in ('loyalty', 'business'):
        evidence = json.loads((OLD / f'comparison-{scenario}.json').read_text(encoding='utf-8'))
        for mode in evidence['modes']:
            name = mode['mode']
            measured = [r for r in samples if r['scenario'] == scenario and r['mode'] == name
                        and r['warmup'] == 'false' and r['status'] == 'ok']
            assert len(measured) == evidence['runs']
            fields = [field for source in mode['disclosed_attributes'] for field in source]
            assert {int(r['payload_json_bytes']) for r in measured} == {mode['payload_json_bytes']}
            rows.append(dict(scenario=scenario, mode=name, numeric_private_fields=len(fields) if name == 'signed-raw' else 0,
                             signed_predicate_positions=len(fields) if name == 'signed-fixed-policy' else 0,
                             directly_disclosed_fields=';'.join(fields), sources=mode['source_signatures'],
                             payload_json_bytes=mode['payload_json_bytes'], main_samples=len(measured),
                             source_run=BASELINE))
    tabulate('disclosure-a.csv', rows)
    write('disclosure-a-source.json', dict(run=BASELINE, records=len(privacy['records']),
          violations=len(privacy['violations']), controls=controls, sha256={name: sha(OLD / name) for name in files}))


def provision_cluster():
    import psycopg

    password = secrets.token_urlsafe(32)
    verifier_password = secrets.token_urlsafe(32)
    password_file = TEMP / 'postgres-password.txt'
    password_file.write_text(password + '\n', encoding='ascii')
    try:
        execute([PG / 'initdb.exe', '-D', TEMP / 'pgdata', '-U', 'appendix_owner',
                 '--pwfile', password_file, '-A', 'scram-sha-256', '-E', 'UTF8', '--no-locale'])
    finally:
        password_file.unlink(missing_ok=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    os.environ.update(
        DATABASE_URL=f'postgresql+psycopg://appendix_owner:{password}@127.0.0.1:{port}/postgres',
        VERIFIER_DATABASE_URL=f'postgresql+psycopg://appendix_verifier:{verifier_password}@127.0.0.1:{port}/postgres',
        KEY_DIRECTORY=str(TEMP / 'keys'), LOG_DIRECTORY=str(TEMP / 'logs'),
        KEY_PASSPHRASE=secrets.token_urlsafe(48), DELIVERY_KEY=secrets.token_hex(32),
        DEMO_PASSWORD=secrets.token_urlsafe(25), PGCLIENTENCODING='UTF8',
    )
    with (TEMP / 'postgres.log').open('wb') as log:
        server = subprocess.Popen(
            [str(PG / 'postgres.exe'), '-D', str(TEMP / 'pgdata'), '-h', '127.0.0.1', '-p', str(port)],
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError(f'Isolated PostgreSQL stopped before startup ({server.returncode})')
            try:
                with psycopg.connect(host='127.0.0.1', port=port, dbname='postgres',
                                     user='appendix_owner', password=password, connect_timeout=1):
                    return server
            except psycopg.OperationalError:
                time.sleep(.25)
        raise RuntimeError('Isolated PostgreSQL did not accept its startup probe')
    except BaseException:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=30)
        raise


def activate_current():
    from sqlalchemy import update
    from apps.api.app.auth import now
    from apps.api.app.db import engine, keys, policies
    from apps.api.app.ecosystem_db import circuit_versions
    from apps.api.app.protocol import generate_key
    from apps.api.app.runtime_v2 import activation, SCHEMAS, CIRCUITS, POLICIES

    with engine.begin() as conn:
        for id in CIRCUITS.values():
            directory = ROOT / 'artifacts' / id
            manifest = directory / 'manifest.json'
            for name, digest in json.loads(manifest.read_text())['files'].items():
                assert sha(directory / name) == digest, name
            conn.execute(circuit_versions.insert().values(
                id=id, version=2, state='ACTIVE', manifest_sha256=sha(manifest), created_at=now()))
        for issuer, schema in SCHEMAS.items():
            id = issuer + '-v2'
            conn.execute(keys.insert().values(id=id, issuer_id=issuer, schema_id=schema, state='ACTIVE',
                         public_key=generate_key(id), valid_from=now() - 1, valid_to=now() + 86400))
        for id, params in POLICIES.items():
            conn.execute(policies.insert().values(id=id, parameters=params, version=2, enabled=True,
                         scenario='loyalty' if id.startswith('loyalty') else 'business'))
        conn.execute(update(activation).where(activation.c.id == 'scenarios-v2').values(enabled=True))


def experiment():
    from sqlalchemy import func, select
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    import test_v2_runtime as h
    from apps.api.app.auth import uid
    from apps.api.app.commerce_db import offers
    from apps.api.app.db import engine, verify_engine, issuances, policies, results, users
    from apps.api.app.protocol import P, b64, canonical, private_key, signing_bytes, unb64
    from apps.api.app.runtime_v2 import POLICIES

    clients = []

    def client(*args):
        item = h.client(*args)
        clients.append(item)
        return item

    try:
        holder = 'appendix-' + uid()[:12]
        shop, issuer = client('abc-shop', holder, True), client('abc-business', 'eshop')
        seller = client('partner-store', 'store')
        wallet, buyer = client('customer-wallet', holder), client('partner-store', holder)
        category = h.call(issuer, '/commerce/manage/catalog', method='GET')['categories'][0]['id']
        item = h.call(issuer, '/commerce/manage/products', dict(category_id=category, name='Sản phẩm thử ngưỡng',
                      description='Dữ liệu mô phỏng để kiểm tra ba ngưỡng đã duyệt', price=900000, stock=20,
                      active=True, featured=False, image='/products/journal.svg'))['id']
        dataset = h.call(shop, '/addresses/dataset', method='GET')
        address = h.call(shop, '/commerce/addresses', dict(recipient='Khách thử nghiệm', phone='0901234567',
                         street='123 Phố Hàng Bài', city='ignored', ward='ignored', province_code='01',
                         ward_code='00070', dataset_version=dataset['version']))['id']
        for _ in range(10):
            h.call(shop, '/commerce/stores/eshop/cart', dict(product_id=item, quantity=1), 'PUT')
            quote = h.call(shop, '/commerce/stores/eshop/quotes', dict(address_id=address, payment_method='BANK_SIM'))['id']
            order = h.call(shop, '/commerce/orders', dict(quote_id=quote))['id']
            payment = h.call(issuer, '/payments/orders/' + order, method='GET')[0]
            h.call(issuer, '/payments/attempts/' + payment['id'] + '/simulate',
                   dict(event_id=uid(), amount=payment['amount'], outcome='PAID'))
            for state in ('CONFIRMED', 'SHIPPED', 'DELIVERED', 'COMPLETED'):
                h.call(issuer, '/commerce/orders/' + order + '/state', dict(state=state))
        time.sleep(1.05)
        secret = str(secrets.randbelow(P - 1) + 1)
        U = h.bind(wallet, secret)
        bundle = h.receive(wallet, issuer, holder)
        source = {k: int(v) for k, v in bundle['opening'].items() if k != 'r'}
        assert source == dict(spending=9000000, completed=10, cancelled=0, total=10), source
        envelope = bundle['envelope']
        credentials = dict(envelope=envelope, signature=bundle['signature'])
        public_key = private_key(envelope['metadata']['key_id']).public_key()
        assert isinstance(public_key, Ed25519PublicKey)
        public_key.verify(unb64(bundle['signature']), signing_bytes(envelope))
        write('synthetic-input.json', source)
        h.call(buyer, '/commerce/stores/partner/cart', dict(product_id='p-ceramics', quantity=1), 'PUT')
        with engine.connect() as conn:
            holder_id = conn.execute(select(users.c.id).where(users.c.email == holder + '@demo.local')).scalar_one()

        def count_issued():
            with engine.connect() as conn:
                return conn.execute(select(func.count()).select_from(issuances).where(
                    issuances.c.holder_id == holder_id, issuances.c.state == 'ISSUED')).scalar_one()

        assert count_issued() == 1
        policy_five = 'loyalty-combined-5m-10-5-v2'
        before = POLICIES[policy_five].copy()
        additions = {}
        rows = []
        versions = set()

        def prove(case, offer, policy, expect_pass):
            checkout = h.call(buyer, '/commerce/stores/partner/quotes', dict(
                address_id=address, offer_id=offer, payment_method='COD'))
            claim = h.call(wallet, '/requests/' + checkout['request_id'] + '/claim')
            request = claim['request']
            assert request['policy_id'] == policy and request['policy_parameters'] == POLICIES[policy]
            raw = execute(['node', 'experiments/v2/appendix-worker.mjs', TEMP], input=json.dumps(dict(
                vault=dict(s=secret, U=U, bundles=[bundle]), claimed=claim, policies=additions,
                phase='approved' if additions else 'baseline')))
            browser = json.loads(raw)
            versions.add(browser['chromium'])
            output = browser['answer']
            presentation = output.get('result', {}).get('presentation')
            assert bool(presentation) == expect_pass, output.get('error')
            backend = None
            if presentation:
                assert presentation['attestations'] == [credentials]
                backend = h.call(wallet, '/presentations', presentation)
                assert backend['outcome'] == 'VERIFIED'
                verification = h.call(buyer, '/commerce/quotes/' + checkout['id'], method='GET')
                assert verification['state'] == 'VERIFIED'
            else:
                assert 'Chưa đủ điều kiện' in output['error']
            with verify_engine.connect() as conn:
                stored = conn.execute(select(results.c.presentation).where(
                    results.c.request_id == request['request_id'])).scalars().all()
            assert stored == ([presentation] if presentation else [])
            safe_request = {**request}
            del safe_request['session_binding']
            write(case + '.json', dict(request=safe_request, q=claim['q'], presentation=presentation,
                  wallet_error=output.get('error'), backend=backend, stored_result_count=len(stored),
                  issued_count=count_issued()))
            if case.startswith('B'):
                rows.append(dict(case=case, policy=policy,
                                 minimum_spending=request['policy_parameters']['minimum_spending'],
                                 wallet='PROOF_CREATED' if presentation else 'CONDITIONS_NOT_MET',
                                 backend=backend['outcome'] if backend else 'NOT_SUBMITTED',
                                 issued_count=count_issued(),
                                 proof_created=bool(presentation)))
            return claim, presentation, backend

        c1, p1, r1 = prove('C1', 'gold-living', policy_five, True)
        c2, p2, r2 = prove('C2', 'gold-living', policy_five, True)
        m = lambda p: p['attestations'][0]['envelope']['metadata']
        e = lambda p: p['attestations'][0]['envelope']
        fields = {
            'attestation_id': (m(p1)['attestation_id'], m(p2)['attestation_id']),
            'status_entry_id': (m(p1)['status_entry_id'], m(p2)['status_entry_id']),
            'U': (p1['public_signals'][1], p2['public_signals'][1]),
            'commitment': (e(p1)['commitment'], e(p2)['commitment']),
            'metadata_field': (e(p1)['metadata_field'], e(p2)['metadata_field']),
            'signature': (p1['attestations'][0]['signature'], p2['attestations'][0]['signature']),
            'policy_id': (c1['request']['policy_id'], c2['request']['policy_id']),
            'request_id': (p1['request_id'], p2['request_id']),
            'nonce': (c1['request']['nonce'], c2['request']['nonce']),
            'operation_id': (c1['request']['operation_id'], c2['request']['operation_id']),
            'result_id': (r1['id'], r2['id']),
            'q': (c1['q'], c2['q']), 'B': (p1['public_signals'][0], p2['public_signals'][0]),
            'proof': (p1['proof'], p2['proof']),
        }
        checks = [dict(field=field, same=a == b) for field, (a, b) in fields.items()]
        assert [check['same'] for check in checks] == [True] * 7 + [False] * 7
        tabulate('linkability-c.csv', checks)

        # Only the approved policies and their offers are added in this private cluster.
        approved = {threshold: f'loyalty-combined-{threshold // 1000000}m-10-5-v2'
                    for threshold in (8000000, 10000000)}
        additions.update({id: {**before, 'minimum_spending': threshold} for threshold, id in approved.items()})
        POLICIES.update(additions)
        with engine.begin() as conn:
            sample_offer = dict(conn.execute(select(offers).where(offers.c.id == 'gold-living')).mappings().one())
            for id, params in additions.items():
                conn.execute(policies.insert().values(id=id, version=2, scenario='loyalty', parameters=params, enabled=True))
                conn.execute(offers.insert().values(**{**sample_offer, 'id': id, 'policy_id': id,
                                    'title': 'Ưu đãi thử ' + id}))
        b1, q1, _ = prove('B1', 'gold-living', policy_five, True)
        b2, q2, _ = prove('B2', approved[8000000], approved[8000000], True)
        b3, _, _ = prove('B3', approved[10000000], approved[10000000], False)
        assert q1['attestations'] == q2['attestations'] == [credentials]
        assert q1['request_id'] != q2['request_id'] and b1['q'] != b2['q'] and q1['proof'] != q2['proof']
        assert count_issued() == 1
        tabulate('reuse-b.csv', rows)
        signed = []
        signer = private_key(envelope['metadata']['key_id'])
        for number, claimed in enumerate((b1, b2, b3), 1):
            req = claimed['request']
            threshold = req['policy_parameters']['minimum_spending']
            statement = dict(metadata=envelope['metadata'], policy_id=req['policy_id'], policy_version=2,
                             policy_parameters=req['policy_parameters'], qualified=source['spending'] >= threshold)
            message = b'EXPERIMENT-SIGNED-OUTCOME-V2\n' + canonical(statement)
            sig = signer.sign(message)
            public_key.verify(sig, message)
            signed.append(dict(case='B' + str(number), body=statement, signature=b64(sig),
                               signature_verified=True))
        assert len({r['signature'] for r in signed}) == 3
        assert [r['body']['qualified'] for r in signed] == [True, True, False]
        write('signed-policy-b.json', signed)
        write('summary.json', dict(run=RUN, base_a=BASELINE, synthetic=True, attestation_issuances=1,
                                  separate_signed_policy_statements=len(signed), chromium=sorted(versions),
                                  c_verified=2, b_verified=2, b_not_submitted=1))
    finally:
        for connection in clients:
            connection.close()
        engine.dispose()
        verify_engine.dispose()


if __name__ == '__main__':
    print(f'Run {RUN}', flush=True)
    classify_a()
    print('A checked against archived JSON and CSV', flush=True)
    hashes = {name: sha(ROOT / name) for name in (
        'apps/api/app/verification.py', 'apps/api/app/runtime_v2.py', 'apps/web/src/proof.worker.ts',
        'circuits/loyalty_combined_v2.circom', 'artifacts/loyalty_combined_v2/manifest.json',
        'experiments/v2/appendix-abc.py', 'experiments/v2/appendix-worker.mjs')}
    stage = 'isolated cluster'
    stopped = False
    server = None
    status = 'incomplete'
    try:
        server = provision_cluster()
        stage = 'isolated schema and fixture seed'
        execute([sys.executable, '-m', 'alembic', 'upgrade', 'head'])
        for script in ('provision-role.py', 'seed.py', 'seed_commerce.py', 'seed_ecosystem.py'):
            execute([sys.executable, 'scripts/' + script])
        activate_current()
        stage = 'C followed by B'
        experiment()
        status = 'complete'
    finally:
        if server is not None and server.poll() is None:
            execute([PG / 'pg_ctl.exe', 'stop', '-D', TEMP / 'pgdata', '-m', 'fast', '-w'])
            server.wait(timeout=30)
            stopped = True
        write('run-status.json', dict(run=RUN, started_at=JST.isoformat(), status=status, stage=stage,
              postgres='isolated local PostgreSQL 18', isolated_server_stopped=stopped,
              source_sha256=hashes, source_unchanged=all(sha(ROOT / n) == h for n, h in hashes.items())))
    print(f'Completed {OUT}', flush=True)
