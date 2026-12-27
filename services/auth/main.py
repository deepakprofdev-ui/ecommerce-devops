import os
from contextlib import asynccontextmanager
import bcrypt
import psycopg
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB = os.environ["DATABASE_URL"]

@asynccontextmanager
async def lifespan(app):
    with psycopg.connect(DB) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (email TEXT PRIMARY KEY, password_hash TEXT NOT NULL)")
    yield

app = FastAPI(lifespan=lifespan)

class User(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8)

def password_bytes(password):
    data = password.encode()
    if len(data) > 72:  # bcrypt's limit
        raise HTTPException(422, "Password too long")
    return data

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/register", status_code=201)
def register(user: User):
    hashed = bcrypt.hashpw(password_bytes(user.password), bcrypt.gensalt()).decode()
    try:
        with psycopg.connect(DB) as conn:
            conn.execute("INSERT INTO users VALUES (%s, %s)", (user.email.lower(), hashed))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Email already registered")
    return {"message": "registered"}

@app.post("/login")
def login(user: User):
    with psycopg.connect(DB) as conn:
        row = conn.execute("SELECT password_hash FROM users WHERE email = %s", (user.email.lower(),)).fetchone()
    if not row or not bcrypt.checkpw(password_bytes(user.password), row[0].encode()):
        raise HTTPException(401, "Invalid email or password")
    return {"message": "login successful"}
