"""Additive v2 controls; no historical rows or issued envelopes rewritten."""
from alembic import op
from sqlalchemy import inspect,text
revision='0005'
down_revision='0004'
def upgrade():
    from apps.api.app.runtime_v2 import activation,reconciliations,fee_refunds
    bind=op.get_bind()
    for table in (activation,reconciliations,fee_refunds):table.create(bind,checkfirst=True)
    if 'protocol_version' not in {c['name'] for c in inspect(bind).get_columns('issuances',schema='source')}:op.execute('ALTER TABLE source.issuances ADD COLUMN protocol_version INTEGER NOT NULL DEFAULT 1 CHECK (protocol_version IN (1,2))')
    op.execute("INSERT INTO registry.protocol_activation(id,enabled) VALUES ('scenarios-v2',false) ON CONFLICT DO NOTHING")
def downgrade():raise RuntimeError('Preserve history; disable protocol activation instead of destructive downgrade.')
