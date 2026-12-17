def stock_of(client, product_id):
    return client.get(f"/products/{product_id}").json()["stock"]


def test_successful_order_reduces_stock_and_totals(client, make_product):
    a = make_product("A-1", price_cents=1250, stock=10)
    b = make_product("B-1", price_cents=399, stock=5)

    r = client.post(
        "/orders",
        json={"items": [
            {"product_id": a["id"], "quantity": 2},
            {"product_id": b["id"], "quantity": 3},
            {"product_id": a["id"], "quantity": 1},  # same product again: quantities add up
        ]},
    )
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["status"] == "placed"
    assert order["total_cents"] == 3 * 1250 + 3 * 399
    assert stock_of(client, a["id"]) == 7
    assert stock_of(client, b["id"]) == 2

    # A later price change must not change the stored order.
    client.patch(f"/products/{a['id']}", json={"price_cents": 9999})
    fetched = client.get(f"/orders/{order['id']}").json()
    assert fetched["total_cents"] == order["total_cents"]
    assert [i["unit_price_cents"] for i in fetched["items"]] == [1250, 399, 1250]
    assert len(client.get("/orders").json()) == 1
    assert client.get("/orders/999").status_code == 404


def test_order_with_too_little_stock_returns_409(client, make_product):
    p = make_product("LOW-1", stock=3)

    r = client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 4}]})
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["product_id"] == p["id"] and detail["available"] == 3 and detail["requested"] == 4
    assert stock_of(client, p["id"]) == 3

    # Two lines of 2 each are 4 in total, which is also too many.
    r = client.post(
        "/orders",
        json={"items": [{"product_id": p["id"], "quantity": 2}, {"product_id": p["id"], "quantity": 2}]},
    )
    assert r.status_code == 409
    assert stock_of(client, p["id"]) == 3
    assert client.get("/orders").json() == []


def test_multi_line_order_with_one_failing_line_changes_nothing(client, make_product):
    ok = make_product("OK-1", stock=10)
    low = make_product("LOW-2", stock=1)

    r = client.post(
        "/orders",
        json={"items": [{"product_id": ok["id"], "quantity": 5}, {"product_id": low["id"], "quantity": 2}]},
    )
    assert r.status_code == 409
    assert stock_of(client, ok["id"]) == 10
    assert stock_of(client, low["id"]) == 1

    r = client.post(
        "/orders",
        json={"items": [{"product_id": ok["id"], "quantity": 5}, {"product_id": 999, "quantity": 1}]},
    )
    assert r.status_code == 404
    assert stock_of(client, ok["id"]) == 10
    assert client.get("/orders").json() == []


def test_invalid_order_input_returns_422(client, make_product):
    p = make_product("V-1")
    assert client.post("/orders", json={"items": []}).status_code == 422
    assert client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 0}]}).status_code == 422
