"""Order placement rules, kept separate from the HTTP layer."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, OrderItem, Product
from app.schemas import OrderCreate


class ProductNotFoundError(Exception):
    def __init__(self, product_id: int):
        self.product_id = product_id
        super().__init__(f"Product {product_id} not found")


class InsufficientStockError(Exception):
    def __init__(self, product: Product, requested: int):
        self.product_id = product.id
        self.requested = requested
        self.available = product.stock
        super().__init__(
            f"Not enough stock for product {product.id} ({product.sku}): "
            f"requested {requested}, available {product.stock}"
        )


def place_order(db: Session, data: OrderCreate) -> Order:
    """Place an order all-or-nothing.

    Every line is checked before anything changes. Stock checks, stock updates
    and the new order are written in one transaction; any error rolls it back.
    """
    # Same product on several lines: add the quantities before checking stock.
    wanted: Counter[int] = Counter()
    for line in data.items:
        wanted[line.product_id] += line.quantity

    try:
        products = {
            p.id: p
            for p in db.scalars(select(Product).where(Product.id.in_(wanted.keys())))
        }
        for product_id, quantity in wanted.items():
            product = products.get(product_id)
            if product is None:
                raise ProductNotFoundError(product_id)
            if product.stock < quantity:
                raise InsufficientStockError(product, quantity)

        order = Order(status="placed")
        for line in data.items:
            product = products[line.product_id]
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    quantity=line.quantity,
                    unit_price_cents=product.price_cents,
                )
            )
        for product_id, quantity in wanted.items():
            products[product_id].stock -= quantity

        db.add(order)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    return order
