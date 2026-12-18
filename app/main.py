import os
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager

import bcrypt
import jwt
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://regalcinema_user:regalcinema_password@postgres:5432/regal_cinema")
JWT_SECRET = os.getenv("JWT_SECRET", "regalcinema-super-secret-jwt-key-2026")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_HOURS = 24 * 7

app = FastAPI(title="RegalCinema Auth Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@contextmanager
def get_db():
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=20)
    password: str = Field(min_length=6, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    role: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def create_token(user: dict) -> str:
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRY_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid token")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user_id = int(payload["sub"])
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, email, phone, role FROM auth.users WHERE id = %s",
                (user_id,),
            )
            user = cur.fetchone()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return dict(user)


@app.get("/")
def root():
    return {
        "theatre": "RegalCinema",
        "service": "auth-service",
        "status": "ok",
        "health": "/api/auth/health",
        "docs": "/docs",
    }


@app.get("/api/auth/health")
def health():
    return {"status": "ok", "service": "auth-service"}


@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest):
    email = req.email.lower().strip()
    pw_hash = bcrypt.hashpw(req.password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM auth.users WHERE email = %s", (email,))
            if cur.fetchone():
                raise HTTPException(status_code=400, detail="An account with this email already exists")

            cur.execute(
                """
                INSERT INTO auth.users (name, email, phone, password_hash, role)
                VALUES (%s, %s, %s, %s, 'CUSTOMER')
                RETURNING id, name, email, phone, role
                """,
                (req.name.strip(), email, req.phone.strip(), pw_hash),
            )
            user = dict(cur.fetchone())

    token = create_token(user)
    return AuthResponse(access_token=token, user=UserOut(**user))


@app.post("/api/auth/login", response_model=AuthResponse)
def login(req: LoginRequest):
    email = req.email.lower().strip()
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, email, phone, password_hash, role FROM auth.users WHERE email = %s",
                (email,),
            )
            row = cur.fetchone()

    if not row or not bcrypt.checkpw(req.password.encode("utf-8"), row["password_hash"].encode("utf-8")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    user = {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "role": row["role"],
    }
    token = create_token(user)
    return AuthResponse(access_token=token, user=UserOut(**user))


@app.get("/api/auth/me", response_model=UserOut)
def me(current_user: dict = Depends(get_current_user)):
    return UserOut(**current_user)
