# services/donor/app.py
import os
import time
import uuid
import logging
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import Table, Column, String, Integer, JSON, DateTime, Enum, create_engine, MetaData, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from minio import Minio
from jose import jwt, JWTError

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("donor-service")

# Config
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://vitalink:vitalinkpass@postgres:5432/vitalink")
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "http://minio:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")
MINIO_BUCKET = os.getenv("MINIO_BUCKET", "donor-docs")
SERVICE_SECRET = os.getenv("SERVICE_SECRET", "change-me")

# Database setup (sync SQLAlchemy for reliability in containerized dev)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData()
SessionLocal = sessionmaker(bind=engine)

# Define tables (simple schema)
donors = Table(
    "donors", metadata,
    Column("id", PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")),
    Column("name", String(255), nullable=False),
    Column("email", String(255), nullable=True),
    Column("phone", String(50), nullable=True),
    Column("blood_group", String(10), nullable=True),
    Column("organs", JSON, nullable=True),
    Column("hla_profile", JSON, nullable=True),
    Column("location", JSON, nullable=True),
    Column("kyc_docs", JSON, nullable=True),
    Column("status", String(50), nullable=False, server_default='available'),
    Column("created_at", Integer, default=lambda: int(time.time()))
)

def init_db():
    try:
        metadata.create_all(engine)
    except OperationalError as e:
        logger.exception("Failed to init DB: %s", e)

# MinIO client & helper
minio_client = Minio(
    endpoint=MINIO_ENDPOINT.replace("http://", "").replace("https://", ""),
    access_key=MINIO_ACCESS_KEY,
    secret_key=MINIO_SECRET_KEY,
    secure=MINIO_ENDPOINT.startswith("https"),
)

def ensure_bucket(bucket_name: str):
    found = minio_client.bucket_exists(bucket_name)
    if not found:
        minio_client.make_bucket(bucket_name)
        logger.info("Created MinIO bucket: %s", bucket_name)

# Auth utilities
def verify_jwt(token: str) -> dict:
    try:
        payload = jwt.decode(token, SERVICE_SECRET, algorithms=["HS256"])
        return payload
    except JWTError as e:
        logger.warning("JWT decode failed: %s", e)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

# Pydantic schemas
class DonorCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: Optional[EmailStr]
    phone: Optional[str]
    blood_group: Optional[str]
    organs: Optional[List[str]] = []

class DonorOut(BaseModel):
    id: str
    name: str
    email: Optional[EmailStr]
    phone: Optional[str]
    blood_group: Optional[str]
    organs: Optional[List[str]]
    kyc_docs: Optional[dict]
    status: str

# App init
app = FastAPI(title="VitaLink Donor Service", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    init_db()
    ensure_bucket(MINIO_BUCKET)
    logger.info("Donor service started — MinIO bucket ensured and DB ready")

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to extract bearer token and verify
def get_current_actor(authorization: Optional[str] = None):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header")
    token = authorization.split(" ", 1)[1]
    return verify_jwt(token)

# Healthcheck
@app.get("/healthz")
def health():
    return {"status": "ok"}

# Create donor (multipart for file uploads)
@app.post("/v1/donors", response_model=DonorOut)
async def create_donor(
    background_tasks: BackgroundTasks,
    name: str = None,
    email: Optional[str] = None,
    phone: Optional[str] = None,
    blood_group: Optional[str] = None,
    organs: Optional[str] = None,
    file: Optional[UploadFile] = File(None),
    db=Depends(get_db),
    actor=Depends(get_current_actor),
):
    if not name:
        raise HTTPException(status_code=400, detail="name is required")

    donor_id = str(uuid.uuid4())
    kyc_meta = None
    if file:
        filename = f"{donor_id}/{int(time.time())}_{file.filename}"
        try:
            content = await file.read()
            minio_client.put_object(MINIO_BUCKET, filename, data=content, length=len(content), content_type=file.content_type)
            kyc_meta = {"bucket": MINIO_BUCKET, "object": filename, "mimetype": file.content_type}
            logger.info("Uploaded KYC file for donor %s to %s/%s", donor_id, MINIO_BUCKET, filename)
        except Exception as e:
            logger.exception("MinIO upload failed: %s", e)
            raise HTTPException(status_code=500, detail="File upload failed")

    ins = donors.insert().values(
        id=donor_id,
        name=name,
        email=email,
        phone=phone,
        blood_group=blood_group,
        organs=organs and organs.split(",") or [],
        kyc_docs=kyc_meta,
        status='available',
        created_at=int(time.time()),
    )
    db.execute(ins)
    db.commit()

    if kyc_meta:
        background_tasks.add_task(process_kyc_async, donor_id, kyc_meta)

    return {
        "id": donor_id,
        "name": name,
        "email": email,
        "phone": phone,
        "blood_group": blood_group,
        "organs": organs and organs.split(",") or [],
        "kyc_docs": kyc_meta,
        "status": 'available',
    }

async def process_kyc_async(donor_id: str, kyc_meta: dict):
    logger.info("Background processing KYC for donor %s: %s", donor_id, kyc_meta)
    time.sleep(0.5)

# Simple GET donor
@app.get("/v1/donors/{donor_id}", response_model=DonorOut)
def get_donor(donor_id: str, db=Depends(get_db), actor=Depends(get_current_actor)):
    sel = donors.select().where(donors.c.id == donor_id)
    row = db.execute(sel).first()
    if not row:
        raise HTTPException(status_code=404, detail="Donor not found")
    return {
        "id": row.id,
        "name": row.name,
        "email": row.email,
        "phone": row.phone,
        "blood_group": row.blood_group,
        "organs": row.organs,
        "kyc_docs": row.kyc_docs,
        "status": row.status,
    }

# List donors (simple)
@app.get("/v1/donors", response_model=List[DonorOut])
def list_donors(limit: int = 50, db=Depends(get_db), actor=Depends(get_current_actor)):
    sel = donors.select().limit(limit)
    rows = db.execute(sel).fetchall()
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "name": r.name,
            "email": r.email,
            "phone": r.phone,
            "blood_group": r.blood_group,
            "organs": r.organs,
            "kyc_docs": r.kyc_docs,
            "status": r.status,
        })
    return out

# Admin-only endpoint example: mark donor reserved
@app.post("/v1/donors/{donor_id}/reserve")
def reserve_donor(donor_id: str, db=Depends(get_db), actor=Depends(get_current_actor)):
    role = actor.get("role")
    if role not in ("operator", "admin"):
        raise HTTPException(status_code=403, detail="Insufficient role")
    upd = donors.update().where(donors.c.id == donor_id).values(status='reserved')
    db.execute(upd)
    db.commit()
    return {"ok": True, "donor_id": donor_id}