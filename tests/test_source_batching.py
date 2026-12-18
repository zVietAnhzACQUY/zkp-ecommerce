"""SQL query growth and source evidence semantics on the isolated PostgreSQL DB."""
from contextlib import contextmanager
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from apps.api.app.db import engine, users
from apps.api.app.commerce_db import shop_orders, order_lines, order_events, refunds
from apps.api.app.ecosystem_db import payments, payment_events
from apps.api.app.runtime_v2 import commerce_rows, fee_refunds, SOURCE_BATCH_SIZE


@pytest.fixture
def source():
    with engine.connect() as conn:
        transaction = conn.begin()
        holder = 'batch-' + uuid4().hex
        conn.execute(users.insert().values(id=holder, email=holder+'@test.local',
                     password_hash='unused', role='CUSTOMER', org=holder, disabled=False))
        def add(count=1, **overrides):
            ids = ['batch-order-'+uuid4().hex for _ in range(count)]
            conn.execute(shop_orders.insert(), [dict(
                id=id, store_id='eshop', user_id=holder, idempotency_key=id,
                state='COMPLETED', address={}, subtotal=10, shipping=3, discount=1,
                total=12, refunded=0, restocked=False, origin='UI',
                created_at=110, updated_at=130, **overrides,
            ) for id in ids])
            conn.execute(order_lines.insert(), [dict(
                id=id+suffix, order_id=id, product_id='e-lamp', name='Test',
                image='', quantity=1, unit_price=price,
            ) for id in ids for suffix,price in [('-a',3),('-b',7)]])
            return ids
        yield conn, holder, add
        transaction.rollback()


@contextmanager
def count_queries(conn):
    statements = []
    def before(*args):
        statements.append(args[2])
    event.listen(conn, 'before_cursor_execute', before)
    try:
        yield statements
    finally:
        event.remove(conn, 'before_cursor_execute', before)


def test_queries_grow_by_batches_and_empty_scope_reads_only_orders(source):
    conn, holder, add = source
    add(SOURCE_BATCH_SIZE + 1)
    with count_queries(conn) as statements:
        rows = commerce_rows(conn, holder, 100, 200, 200)
    assert len(rows) == SOURCE_BATCH_SIZE + 1
    assert len(statements) == 11  # One cohort query, five evidence queries per batch.
    with count_queries(conn) as statements:
        assert commerce_rows(conn, 'unknown-holder', 100, 200, 200) == []
    assert len(statements) == 1


def test_payment_matching_event_minima_and_refund_order(source):
    conn, holder, add = source
    id = add()[0]
    conn.execute(order_events.insert(), [dict(id=uuid4().hex, order_id=id,
                 actor_id=holder, state=state, note='', at=at)
                 for state,at in [('COMPLETED',150),('COMPLETED',130),('SHIPPED',120)]])
    payment = uuid4().hex
    conn.execute(payments.insert().values(id=payment, order_id=id, store_id='eshop',
                 method='BANK_SIM', state='PAID', amount=12, received=12, refunded=0,
                 created_at=110, expires_at=300))
    conn.execute(payment_events.insert(), [dict(id=uuid4().hex, payment_id=payment,
                 source_event_id=uuid4().hex, kind=kind, source='TEST', amount=amount,
                 actor_id=holder, at=at) for kind,amount,at in
                 [('PAID',11,111),('FAILED',12,112),('PAID',12,125),('PAID',12,121)]])
    # Insert reverse order: allocation must use (at, id), not retrieval order.
    conn.execute(refunds.insert(), [dict(id=id+suffix, order_id=id,
                 idempotency_key=suffix, amount=amount, restock=False,
                 actor_id=holder, reason='Test', at=140)
                 for suffix,amount in [('-refund-b',2),('-refund-a',1)]])
    conn.execute(fee_refunds.insert().values(id=id+'-fee',order_id=id,amount=3,
                 idempotency_key='fee',reason='Test',at=210))
    payload = commerce_rows(conn,holder,100,200,200)[0]['payload']
    assert payload['paid_at'] == 121
    assert payload['completed_at'] == 130 and payload['handover_at'] == 120
    assert payload['cancelled_at'] is None
    assert [r['id'] for r in payload['refunds']] == [id+'-refund-a',id+'-refund-b',id+'-fee']
    assert payload['refunds'][0]['goods_by_line'] == {id+'-a':0,id+'-b':1}
    assert payload['refunds'][1]['goods_by_line'] == {id+'-a':1,id+'-b':1}
    assert payload['refunds'][2]['goods_by_line'] == {}
    assert payload['refunds'][2]['confirmed_at'] == 210  # Rules apply cutoff later.


def test_cohort_scope_and_invalid_seed_are_preserved(source):
    conn,holder,add = source
    ids = add(5)
    conn.execute(shop_orders.update().where(shop_orders.c.id==ids[1]).values(origin='TEST'))
    conn.execute(shop_orders.update().where(shop_orders.c.id==ids[2]).values(store_id='store'))
    conn.execute(shop_orders.update().where(shop_orders.c.id==ids[3]).values(created_at=200))
    conn.execute(shop_orders.update().where(shop_orders.c.id==ids[4]).values(created_at=99))
    assert [r['source_order_id'] for r in commerce_rows(conn,holder,100,200,200)] == ids[:1]
    conn.execute(shop_orders.update().where(shop_orders.c.id==ids[0]).values(origin='SEED'))
    with pytest.raises(HTTPException) as error:
        commerce_rows(conn,holder,100,200,200)
    assert error.value.detail == 'SOURCE_VERSION_REQUIRED'


def test_missing_line_evidence_is_not_silently_accepted(source):
    conn,holder,add = source
    id = add()[0]
    conn.execute(order_lines.delete().where(order_lines.c.id==id+'-a'))
    with pytest.raises(HTTPException) as error:
        commerce_rows(conn,holder,100,200,200)
    assert error.value.detail == 'SOURCE_VERSION_REQUIRED'
