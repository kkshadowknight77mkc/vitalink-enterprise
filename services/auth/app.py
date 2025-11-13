# services/auth/app.py
import os
import time
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, String, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext
from jose import jwt, JWTError

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://vitalink:vitalinkpass@postgres:5432/vitalink")
SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_SECONDS = 3600 * 8

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="donor")
    created_at = Column(Integer, default=int(time.time()))

Base.metadata.create_all(bind=engine)

class UserCreate(BaseModel):
    username: str
    password: str
    role: Optional[str] = "donor"

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

app = FastAPI(title="VitaLink Auth Service")

def verify_password(plain, hashed):
    return pwd_ctx.verify(plain, hashed)

def get_password_hash(p):
    return pwd_ctx.hash(p)

def create_access_token(data: dict, expires_delta: Optional[int] = None):
    to_encode = data.copy()
    expire = int(time.time()) + (expires_delta or ACCESS_TOKEN_EXPIRE_SECONDS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/signup", response_model=Token)
def signup(u: UserCreate):
    db = SessionLocal()
    existing = db.query(User).filter(User.username==u.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="User exists")
    user = User(id=u.username, username=u.username, hashed_password=get_password_hash(u.password), role=u.role)
    db.add(user); db.commit()
    token = create_access_token({"sub": u.username, "role": u.role})
    return {"access_token": token}

@app.post("/login", response_model=Token)
def login(u: UserCreate):
    db = SessionLocal()
    user = db.query(User).filter(User.username==u.username).first()
    if not user or not verify_password(u.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    token = create_access_token({"sub": user.username, "role": user.role})
    return {"access_token": token}