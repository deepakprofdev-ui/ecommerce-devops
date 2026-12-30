import os
from contextlib import asynccontextmanager

import httpx
import jwt
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from prometheus_fastapi_instrumentator import Instrumentator
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

DB = os.environ["DATABASE_URL"]
SECRET = os.environ["JWT_SECRET"]
PRODUCT_URL = os.environ["PRODUCT_URL"]

bearer = HTTPBearer()
auth_dependency = Depends(bearer)

def connect():
    return psycopg.connect(DB, row_factory=dict_row)

@asynccontextmanager
async def lifespan(app):
    with connect() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS orders (id SERIAL PRIMARY KEY, email TEXT NOT NULL, product_id INTEGER NOT NULL, quantity INTEGER NOT NULL, total_paise BIGINT NOT NULL)")
    yield

app = FastAPI(lifespan=lifespan)
Instrumentator().instrument(app).expose(app)

class Order(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)

def current_user(creds: HTTPAuthorizationCredentials = auth_dependency):
    try:
        return jwt.decode(creds.credentials, SECRET, algorithms=["HS256"])["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/orders", status_code=201)
def create_order(order: Order, user: str = Depends(current_user)):
    try:
        res = httpx.get(f"{PRODUCT_URL}/products/{order.product_id}", timeout=3)
    except httpx.RequestError:
        raise HTTPException(503, "Product service unavailable")
    if res.status_code == 404:
        raise HTTPException(404, "Product not found")
    if res.status_code != 200:
        raise HTTPException(503, "Product service error")
    total = res.json()["price_paise"] * order.quantity
    with connect() as conn:
        return conn.execute(
            "INSERT INTO orders (email, product_id, quantity, total_paise) VALUES (%s, %s, %s, %s) RETURNING *",
            (user, order.product_id, order.quantity, total),
        ).fetchone()

@app.get("/orders")
def my_orders(user: str = Depends(current_user)):
    with connect() as conn:
        return conn.execute("SELECT * FROM orders WHERE email = %s ORDER BY id", (user,)).fetchall()
