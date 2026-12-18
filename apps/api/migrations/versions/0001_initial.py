"""Isolated identity/source/registry/verifier schemas."""
from alembic import op
from apps.api.app.db import metadata
revision='0001'
down_revision=None
def upgrade():
    for s in ['identity','source','registry','verifier']:op.execute(f'CREATE SCHEMA {s}')
    metadata.create_all(op.get_bind())
def downgrade():
    raise RuntimeError('Destructive reset is intentionally manual for this demo.')
