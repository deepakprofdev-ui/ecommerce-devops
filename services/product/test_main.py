from fastapi.testclient import TestClient
from main import app


def test_list_products():
    with TestClient(app) as client:
        assert client.get("/products").status_code == 200

def test_add_needs_token():
    with TestClient(app) as client:
        res = client.post("/products", json={"name": "Pen", "price_paise": 1000})
        assert res.status_code in (401, 403)
