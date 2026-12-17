# StockPilot

A small inventory and order management API built with FastAPI, SQLAlchemy 2.0 and SQLite.
Products have a SKU, price (integer cents) and stock; orders take stock away all-or-nothing
and keep the unit price each item had when it was ordered.

## Install

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Seed sample data

```bash
python -m scripts.seed
```

Adds about 15 fake products and 2 sample orders. Running it again adds nothing new.
The database file is `./stockpilot.db`; set `STOCKPILOT_DB` to use another path.

## Run

```bash
uvicorn app.main:app --reload
```

Interactive docs: http://127.0.0.1:8000/docs

## Test

```bash
pytest
```

Tests use an in-memory database and never touch `stockpilot.db`.

## Examples

```bash
curl -X POST localhost:8000/products -H 'Content-Type: application/json' -d '{"sku":"DEMO-1","name":"Demo Mug","price_cents":1299,"stock":10}'
curl -X POST localhost:8000/orders -H 'Content-Type: application/json' -d '{"items":[{"product_id":1,"quantity":2}]}'
```
