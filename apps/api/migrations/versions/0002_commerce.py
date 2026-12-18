"""Add commerce, immutable checkout quotes and collaboration workflow."""
from alembic import op
from sqlalchemy import Column,BigInteger,inspect
from apps.api.app.db import metadata
revision='0002'
down_revision='0001'
def upgrade():
    from apps.api.app import commerce_db
    op.execute('CREATE SCHEMA commerce')
    metadata.create_all(op.get_bind())
    present={c['name'] for c in inspect(op.get_bind()).get_columns('issuances',schema='source')}
    for name in ['period_start','period_end']:
        if name not in present:op.add_column('issuances',Column(name,BigInteger),schema='source')
def downgrade():raise RuntimeError('No destructive automatic downgrade; preserve existing orders and credentials.')
