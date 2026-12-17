"""Fill the database with fake sample data. Safe to run more than once.

Run from the project root:  python -m scripts.seed
"""

from sqlalchemy import func, select

from app.database import Base, SessionLocal, engine
from app.models import Order, Product
from app.schemas import OrderCreate, OrderItemIn
from app.services.orders import place_order

# (sku, name, price_cents, stock) - all invented.
PRODUCTS = [
    ("SP-MUG-001", "Ceramic Mug, Slate", 1299, 40),
    ("SP-MUG-002", "Ceramic Mug, Sand", 1299, 35),
    ("SP-NTB-010", "Dot Grid Notebook A5", 899, 120),
    ("SP-NTB-011", "Lined Notebook A4", 1149, 80),
    ("SP-PEN-020", "Gel Pen, Black (3 pack)", 499, 200),
    ("SP-PEN-021", "Fineliner Set (6)", 1499, 60),
    ("SP-BAG-030", "Canvas Tote Bag", 1850, 45),
    ("SP-BTL-040", "Steel Water Bottle 750ml", 2499, 30),
    ("SP-LMP-050", "Desk Lamp, Matte White", 4599, 15),
    ("SP-CBL-060", "USB-C Cable 1m", 999, 150),
    ("SP-STD-070", "Bamboo Laptop Stand", 3999, 20),
    ("SP-PLN-080", "Weekly Desk Planner", 1599, 70),
    ("SP-CLP-090", "Binder Clips (24)", 349, 300),
    ("SP-TAP-100", "Washi Tape Set (5)", 799, 90),
    ("SP-CHR-110", "Seat Cushion, Grey", 2899, 0),
]

SAMPLE_ORDERS = [
    [("SP-MUG-001", 2), ("SP-NTB-010", 3)],
    [("SP-LMP-050", 1), ("SP-CBL-060", 2), ("SP-PEN-020", 1)],
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = set(db.scalars(select(Product.sku)))
        new = [
            Product(sku=sku, name=name, price_cents=price, stock=stock)
            for sku, name, price, stock in PRODUCTS
            if sku not in existing
        ]
        db.add_all(new)
        db.commit()
        print(f"Products: added {len(new)}, {len(existing)} already present.")

        # Sample orders are only placed into a database that has no orders yet,
        # so a second run doesn't add (or take stock for) them again.
        if db.scalar(select(func.count(Order.id))):
            print("Orders: already present, skipped.")
            return
        ids = {sku: pid for sku, pid in db.execute(select(Product.sku, Product.id))}
        for lines in SAMPLE_ORDERS:
            items = [OrderItemIn(product_id=ids[sku], quantity=qty) for sku, qty in lines]
            order = place_order(db, OrderCreate(items=items))
            print(f"Orders: placed order {order.id}, total {order.total_cents} cents.")


if __name__ == "__main__":
    seed()
