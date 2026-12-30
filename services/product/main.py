import os
from contextlib import asynccontextmanager
from prometheus_fastapi_instrumentator import Instrumentator

import jwt
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

DB = os.environ["DATABASE_URL"]
SECRET = os.environ["JWT_SECRET"]

bearer = HTTPBearer()
auth_dependency = Depends(bearer)

def connect():
    return psycopg.connect(DB, row_factory=dict_row)

@asynccontextmanager
async def lifespan(app):
    with connect() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS products (id SERIAL PRIMARY KEY, name TEXT NOT NULL, price_paise INTEGER NOT NULL)")
    yield

app = FastAPI(lifespan=lifespan)
Instrumentator().instrument(app).expose(app)

class Product(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    price_paise: int = Field(gt=0)

def current_user(creds: HTTPAuthorizationCredentials = auth_dependency):
    try:
        return jwt.decode(creds.credentials, SECRET, algorithms=["HS256"])["sub"]
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/products")
def list_products():
    with connect() as conn:
        return conn.execute("SELECT * FROM products ORDER BY id").fetchall()

@app.get("/products/{product_id}")
def get_product(product_id: int):
    with connect() as conn:
        row = conn.execute("SELECT * FROM products WHERE id = %s", (product_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Product not found")
    return row

@app.post("/products", status_code=201)
def add_product(product: Product, user: str = Depends(current_user)):
    with connect() as conn:
        return conn.execute(
            "INSERT INTO products (name, price_paise) VALUES (%s, %s) RETURNING *",
            (product.name, product.price_paise),
        ).fetchone()
