import httpx
import jwt
from fastapi.testclient import TestClient
from main import PRODUCT_URL, SECRET, app

headers = {"Authorization": "Bearer " + jwt.encode({"sub": "test@test.com"}, SECRET, algorithm="HS256")}

def test_create_order():
    product = httpx.post(f"{PRODUCT_URL}/products", json={"name": "Pen", "price_paise": 1000}, headers=headers).json()
    with TestClient(app) as client:
        res = client.post("/orders", json={"product_id": product["id"], "quantity": 2}, headers=headers)
        assert res.status_code == 201
        assert res.json()["total_paise"] == 2000

def test_needs_token():
    with TestClient(app) as client:
        assert client.get("/orders").status_code in (401, 403)
