"""Application sessions, methods/events, source outbox and provenance (additive)."""
from alembic import op
from sqlalchemy import inspect,Column,String,BigInteger,Boolean
from apps.api.app.db import metadata
revision='0003'
down_revision='0002'
def upgrade():
    from apps.api.app import commerce_db,ecosystem_db
    metadata.create_all(op.get_bind())
    specs={'identity.sessions':[('app_id',String,'legacy')],'identity.users':[('data_origin',String,'LEGACY')],
      'commerce.products':[('data_origin',String,'LEGACY')],'commerce.addresses':[('province_code',String,None),('ward_code',String,None),('dataset_version',String,None),('is_default',Boolean,False)],
      'commerce.orders':[('payment_method',String,'COD'),('payment_state',String,'UNPAID')],
      'verifier.requests':[('verifier_app',String,'legacy')],'verifier.checkout_quotes':[('payment_method',String,'COD')]}
    for fullname,cols in specs.items():
        schema,table=fullname.split('.');existing={c['name'] for c in inspect(op.get_bind()).get_columns(table,schema=schema)}
        for name,kind,default in cols:
            if name not in existing:
                op.add_column(table,Column(name,kind,nullable=True),schema=schema)
                if default is not None:
                    from sqlalchemy import text
                    op.get_bind().execute(text(f'UPDATE {fullname} SET {name}=:v'),{'v':default})
    # Classification uses exact known harness patterns AND demo email domain. Nothing is deleted.
    op.execute("UPDATE identity.users SET data_origin='TEST' WHERE email LIKE '%@demo.local' AND (id LIKE 'test-customer-%' OR id LIKE 'test-business-%' OR id LIKE 'buyer-%' OR id LIKE 'other-%' OR id LIKE 'case-business-%' OR id LIKE 'case-partner-%')")
    op.execute("UPDATE commerce.products SET data_origin='TEST' WHERE name LIKE 'Test product %' AND (id LIKE 'stock-%' OR id LIKE 'single-%' OR id LIKE 'partner-%')")
    op.execute("UPDATE commerce.orders SET origin='TEST' WHERE user_id IN (SELECT id FROM identity.users WHERE data_origin='TEST')")
def downgrade():raise RuntimeError('No destructive automatic downgrade.')
