from uuid import uuid4

from fastapi.testclient import TestClient
from main import app


def test_register_login_me():
    user = {"email": f"{uuid4()}@test.com", "password": "password123"}
    with TestClient(app) as client:
        assert client.post("/register", json=user).status_code == 201
        token = client.post("/login", json=user).json()["access_token"]
        res = client.get("/me", headers={"Authorization": f"Bearer {token}"})
        assert res.json() == {"email": user["email"]}

def test_bad_token():
    with TestClient(app) as client:
        res = client.get("/me", headers={"Authorization": "Bearer nonsense"})
        assert res.status_code == 401
