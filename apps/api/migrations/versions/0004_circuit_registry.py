"""Pin existing artifact manifests and allow operational pause without changing relations."""
from alembic import op
revision='0004'
down_revision='0003'
def upgrade():
    from apps.api.app.ecosystem_db import circuit_versions
    from apps.api.app.config import ROOT
    import hashlib,time
    circuit_versions.create(op.get_bind(),checkfirst=True)
    from sqlalchemy.dialects.postgresql import insert
    for id in ('loyalty_threshold_v1','business_operations_v1'):
        if not (ROOT/'artifacts'/id/'manifest.json').exists():continue
        sha=hashlib.sha256((ROOT/'artifacts'/id/'manifest.json').read_bytes()).hexdigest()
        op.get_bind().execute(insert(circuit_versions).values(id=id,version=1,state='ACTIVE',manifest_sha256=sha,created_at=int(time.time())).on_conflict_do_nothing())
def downgrade():raise RuntimeError('No destructive downgrade: preserve registry history.')
