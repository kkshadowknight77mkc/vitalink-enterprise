# services/request/app.py (updated)
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
import os, time, uuid, json
from sqlalchemy import create_engine, MetaData, Table, Column, String, Integer, JSON, text, select
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL','postgresql://vitalink:vitalinkpass@postgres:5432/vitalink')
engine = create_engine(DATABASE_URL)
metadata = MetaData()
SessionLocal = sessionmaker(bind=engine)

requests = Table(
    'requests', metadata,
    Column('id', PGUUID(as_uuid=True), primary_key=True, server_default=text('gen_random_uuid()')),
    Column('patient_info', JSON),
    Column('organ_type', String(50)),
    Column('blood_group', String(10)),
    Column('urgency', Integer, server_default='3'),
    Column('hospital_id', String(100)),
    Column('location', JSON),
    Column('status', String(50), server_default='open'),
    Column('created_at', Integer, default=lambda: int(time.time()))
)

metadata.create_all(engine)

class RequestCreate(BaseModel):
    patient_info: dict
    organ_type: str
    blood_group: str
    urgency: int = 3
    hospital_id: str = None
    location: dict = None

app = FastAPI(title='VitaLink Request Service')

@app.post('/v1/requests')
def create_request(r: RequestCreate):
    db = SessionLocal()
    req_id = str(uuid.uuid4())
    ins = requests.insert().values(id=req_id, patient_info=r.patient_info, organ_type=r.organ_type, blood_group=r.blood_group, urgency=r.urgency, hospital_id=r.hospital_id, location=r.location, created_at=int(time.time()))
    db.execute(ins); db.commit()
    return {'id': req_id, 'status': 'created'}

@app.get('/v1/requests')
def list_requests(limit: int = 50):
    db = SessionLocal()
    rows = db.execute(select([requests.c.id, requests.c.patient_info, requests.c.organ_type, requests.c.blood_group, requests.c.urgency, requests.c.location]).limit(limit)).fetchall()
    out = []
    for r in rows:
        out.append({'id': str(r.id), 'patient_info': r.patient_info, 'organ_type': r.organ_type, 'blood_group': r.blood_group, 'urgency': r.urgency, 'location': r.location})
    return out

@app.get('/healthz')
def health():
    return {'status':'ok'}