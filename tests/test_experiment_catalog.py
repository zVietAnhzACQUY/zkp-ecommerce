"""The experiment prepares varied products without changing recipe values."""
import json
from sqlalchemy import select
from apps.api.app.db import engine
from apps.api.app.commerce_db import shop_orders, order_lines, products
from experiments.v2.prepare import prepare


def test_varied_products_preserve_source_recipe(tmp_path):
    prepare(tmp_path, ['l-pass'])
    dataset = json.loads((tmp_path / 'dataset.json').read_text(encoding='utf-8'))
    case = dataset['cases'][0]
    with engine.connect() as conn:
        orders = conn.execute(select(shop_orders).where(shop_orders.c.id.in_(case['order_ids']))).mappings().all()
        lines = conn.execute(select(order_lines).where(order_lines.c.order_id.in_(case['order_ids']))).mappings().all()
        ids = {line['product_id'] for line in lines}
        items = conn.execute(select(products).where(products.c.id.in_(ids))).mappings().all()
    assert len(orders) == case['total'] == 10
    assert len(lines) == len(orders)
    assert all(line['quantity'] == 1 and line['unit_price'] == case['price'] for line in lines)
    assert len({item['name'] for item in items}) >= 4
    assert len({item['image'] for item in items}) >= 4
    assert case['expected_values'] == {'spending':'6000000','completed':'10','cancelled':'0','total':'10'}
