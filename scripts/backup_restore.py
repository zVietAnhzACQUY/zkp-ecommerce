"""Consistent pg_dump snapshot, restore to a NEW project DB, verify every table digest.
No existing DB is overwritten. The restored test DB is retained for inspection.
"""
import sys,os,subprocess,secrets,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url
from apps.api.app.config import DATABASE_URL,ROOT

def recover_material(directory,restored):
    """Verify encrypted configuration/key recovery and exact public prover artifacts."""
    import base64,zipfile
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes,serialization
    passphrase=os.environ['KEY_PASSPHRASE'].encode()
    package={'environment':(ROOT/'.env').read_text(encoding='utf-8-sig'),'keys':{p.name:p.read_text(encoding='ascii') for p in (ROOT/'.local/keys').glob('*.pem')}}
    salt=secrets.token_bytes(16);nonce=secrets.token_bytes(12)
    def derive():return PBKDF2HMAC(algorithm=hashes.SHA256(),length=32,salt=salt,iterations=600000).derive(passphrase)
    sealed=AESGCM(derive()).encrypt(nonce,json.dumps(package).encode(),b'ZKP-BACKUP-V1')
    encode=lambda b:base64.b64encode(b).decode()
    (directory/'secrets.aes.json').write_text(json.dumps({'format':'zkp-backup/v1','kdf':'PBKDF2-SHA256','iterations':600000,'salt':encode(salt),'nonce':encode(nonce),'ciphertext':encode(sealed)}),encoding='utf-8')
    recovered=json.loads(AESGCM(derive()).decrypt(nonce,sealed,b'ZKP-BACKUP-V1'))
    if recovered!=package:raise RuntimeError('Encrypted configuration recovery differs')
    registered=dict(restored.execute('SELECT id,public_key FROM registry.keys').fetchall());checked=0
    for name,pem in recovered['keys'].items():
        key_id=name.removesuffix('.pem')
        if key_id not in registered:continue
        key=serialization.load_pem_private_key(pem.encode(),password=passphrase)
        pub=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
        if base64.urlsafe_b64encode(pub).decode().rstrip('=')!=registered[key_id]:raise RuntimeError('Recovered key registry mismatch')
        challenge=secrets.token_bytes(32);key.public_key().verify(key.sign(challenge),challenge);checked+=1
    if checked!=len(registered):raise RuntimeError('Backup does not cover every registered signing key')
    artifacts={}
    with zipfile.ZipFile(directory/'artifacts.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for id in ('loyalty_threshold_v1','business_operations_v1','loyalty_combined_v2','business_reconciled_v2'):
            if not (ROOT/'artifacts'/id/'manifest.json').exists():continue
            parent=(ROOT/'artifacts'/id).resolve();manifest=json.loads((parent/'manifest.json').read_text())
            for file in ['manifest.json',*manifest['files']]:
                path=(parent/file).resolve()
                if not path.is_relative_to(parent):raise RuntimeError('Unexpected artifact path')
                name=id+'/'+file;archive.write(path,name);artifacts[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    with zipfile.ZipFile(directory/'artifacts.zip') as archive:
        if any(hashlib.sha256(archive.read(name)).hexdigest()!=sha for name,sha in artifacts.items()):raise RuntimeError('Artifact archive recovery mismatch')
    return {'encrypted_environment_and_keys':'PASS','signing_keys_recovered_and_verified':checked,'artifact_files_recovered_and_verified':len(artifacts),'recovery_passphrase':'Existing KEY_PASSPHRASE is required; keep an offline protected copy separate from backup. No plaintext secrets written.'}

def database_hashes(conn):
    result={}
    tables=conn.execute("SELECT table_schema,table_name FROM information_schema.tables WHERE table_type='BASE TABLE' AND table_schema IN ('identity','source','registry','verifier','commerce','public') ORDER BY 1,2").fetchall()
    for schema,table in tables:
        rows=conn.execute(sql.SQL('SELECT row_to_json(t)::text FROM {}.{} t').format(sql.Identifier(schema),sql.Identifier(table))).fetchall()
        encoded=sorted(json.dumps(json.loads(r[0]),ensure_ascii=False,sort_keys=True,separators=(',',':')) for r in rows)
        result[schema+'.'+table]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(encoded).encode()).hexdigest()}
    return result

def main():
    url=make_url(DATABASE_URL)
    if (url.host,url.port,url.database)!=('127.0.0.1',15440,'zkp_ecommerce_new'):raise RuntimeError('Backup is scoped to the new project only.')
    name='zkp_restore_check_'+secrets.token_hex(6)
    directory=ROOT/'.local/backups'/name;directory.mkdir(parents=True)
    args=dict(host=url.host,port=url.port,user=url.username,password=url.password)
    with psycopg.connect(**args,dbname=url.database) as source:
        source.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        snapshot=source.execute('SELECT pg_export_snapshot()').fetchone()[0]
        expected=database_hashes(source)
        with (directory/'database.dump').open('wb') as output:
            r=subprocess.run(['docker','compose','exec','-T','db','pg_dump','-U',url.username,'-d',url.database,'-Fc','--snapshot='+snapshot],cwd=ROOT,stdout=output,stderr=subprocess.PIPE)
        if r.returncode:raise RuntimeError('Project pg_dump failed')
    with psycopg.connect(**args,dbname=url.database,autocommit=True) as admin:
        admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    with (directory/'database.dump').open('rb') as data:
        r=subprocess.run(['docker','compose','exec','-T','db','pg_restore','-U',url.username,'-d',name,'--no-owner','--exit-on-error'],cwd=ROOT,stdin=data,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    if r.returncode:raise RuntimeError('Restore failed; new DB retained: '+name)
    with psycopg.connect(**args,dbname=name) as restored:
        actual=database_hashes(restored)
        material=recover_material(directory,restored)
    report={'database':name,'scope':'Consistent DB restore, encrypted environment/signing-key recovery in memory, exact prover artifact archive integrity. Holder vaults are backed up separately by Holder.','tables':actual,'matches':actual==expected,'recovery_material':material,'dump_sha256':hashlib.sha256((directory/'database.dump').read_bytes()).hexdigest()}
    (directory/'restore-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if actual!=expected:raise RuntimeError('Restored database differs; retained for inspection: '+name)
    print(json.dumps({'restore':'PASS','database':name,'tables':len(actual),'report':str(directory/'restore-report.json')}))
if __name__=='__main__':main()
