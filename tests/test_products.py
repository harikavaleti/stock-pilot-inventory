def test_create_and_read_product(client):
    r = client.post(
        "/products", json={"sku": "ABC-1", "name": "Widget", "price_cents": 1250, "stock": 7}
    )
    assert r.status_code == 201
    created = r.json()
    assert created["sku"] == "ABC-1" and created["price_cents"] == 1250 and created["stock"] == 7

    r = client.get(f"/products/{created['id']}")
    assert r.status_code == 200
    assert r.json() == created
    assert client.get("/products").json() == [created]
    assert client.get("/products/999").status_code == 404


def test_duplicate_sku_returns_409(client, make_product):
    make_product("DUP-1")
    r = client.post("/products", json={"sku": "DUP-1", "name": "Again", "price_cents": 1, "stock": 1})
    assert r.status_code == 409


def test_invalid_product_input_returns_422(client):
    bad_payloads = [
        {"sku": "X-1", "name": "Neg price", "price_cents": -1, "stock": 1},
        {"sku": "X-2", "name": "Neg stock", "price_cents": 1, "stock": -5},
        {"sku": "X-3", "name": "   ", "price_cents": 1, "stock": 1},
        {"sku": "", "name": "Empty sku", "price_cents": 1, "stock": 1},
        {"sku": "X" * 41, "name": "Long sku", "price_cents": 1, "stock": 1},
        {"sku": "X-4", "name": "Float price", "price_cents": 9.99, "stock": 1},
    ]
    for payload in bad_payloads:
        assert client.post("/products", json=payload).status_code == 422, payload


def test_update_and_delete_product(client, make_product):
    product = make_product("UPD-1", price_cents=500, stock=3)
    pid = product["id"]

    r = client.patch(f"/products/{pid}", json={"price_cents": 650, "stock": 9})
    assert r.status_code == 200
    body = r.json()
    assert body["price_cents"] == 650 and body["stock"] == 9 and body["name"] == product["name"]
    assert client.patch(f"/products/{pid}", json={"stock": -1}).status_code == 422
    assert client.patch("/products/999", json={"stock": 1}).status_code == 404

    assert client.delete(f"/products/{pid}").status_code == 204
    assert client.get(f"/products/{pid}").status_code == 404
    assert client.delete(f"/products/{pid}").status_code == 404

    # A product that appears in an order cannot be deleted.
    used = make_product("ORD-1")
    order = {"items": [{"product_id": used["id"], "quantity": 1}]}
    assert client.post("/orders", json=order).status_code == 201
    assert client.delete(f"/products/{used['id']}").status_code == 409
